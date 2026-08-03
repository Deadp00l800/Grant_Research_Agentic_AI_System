import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";

async function requireMembership(conversationId: string) {
  const session = await auth();
  const userId = session?.user?.id;
  if (!userId) return { userId: null as never, ok: false as const };

  const membership = await db.conversationUser.findUnique({
    where: { conversationId_userId: { conversationId, userId } },
  });

  return { userId, ok: !!membership };
}

export async function GET(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id: conversationId } = await params;
  const { userId, ok } = await requireMembership(conversationId);
  if (!ok) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { searchParams } = new URL(request.url);
  const after = searchParams.get("after");

  const messages = await db.message.findMany({
    where: {
      conversationId,
      ...(after ? { createdAt: { gt: new Date(after) } } : {}),
    },
    orderBy: { createdAt: "asc" },
    include: { sender: { select: { id: true, name: true } } },
  });

  await db.conversationUser.update({
    where: { conversationId_userId: { conversationId, userId } },
    data: { lastReadAt: new Date() },
  });

  return NextResponse.json({ messages });
}

export async function POST(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id: conversationId } = await params;
  const { userId, ok } = await requireMembership(conversationId);
  if (!ok) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const body = await request.json().catch(() => null);
  const text = String(body?.body ?? "").trim().slice(0, 2000);
  if (!text) return NextResponse.json({ error: "Message is empty" }, { status: 400 });

  const message = await db.message.create({
    data: { conversationId, senderId: userId, body: text },
    include: { sender: { select: { id: true, name: true } } },
  });

  await db.conversationUser.update({
    where: { conversationId_userId: { conversationId, userId } },
    data: { lastReadAt: new Date() },
  });

  return NextResponse.json({ message });
}
