import { redirect, notFound } from "next/navigation";
import Link from "next/link";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import MessageThread from "@/components/MessageThread";

export default async function ConversationPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id: conversationId } = await params;
  const session = await auth();
  if (!session?.user?.id) redirect("/login");
  const userId = session.user.id;

  const membership = await db.conversationUser.findUnique({
    where: { conversationId_userId: { conversationId, userId } },
  });
  if (!membership) notFound();

  const conversation = await db.conversation.findUnique({
    where: { id: conversationId },
    include: {
      members: { include: { user: { select: { id: true, name: true } } } },
      messages: {
        orderBy: { createdAt: "asc" },
        include: { sender: { select: { id: true, name: true } } },
      },
    },
  });
  if (!conversation) notFound();

  await db.conversationUser.update({
    where: { conversationId_userId: { conversationId, userId } },
    data: { lastReadAt: new Date() },
  });

  const other = conversation.members.find((m) => m.userId !== userId);

  return (
    <div className="mx-auto max-w-2xl px-4 py-10 flex flex-col h-[calc(100vh-8rem)]">
      <Link href="/messages" className="text-sm text-stage-purple font-bold mb-2">
        &larr; Messages
      </Link>
      <h1 className="font-display text-2xl text-velvet-night mb-4">
        {other?.user.name ?? "Conversation"}
      </h1>

      <MessageThread
        conversationId={conversationId}
        currentUserId={userId}
        initialMessages={conversation.messages.map((m) => ({
          id: m.id,
          body: m.body,
          createdAt: m.createdAt.toISOString(),
          sender: m.sender,
        }))}
      />
    </div>
  );
}
