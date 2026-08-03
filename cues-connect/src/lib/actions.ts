"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { randomBytes } from "crypto";
import { db } from "@/lib/db";
import { requireUserId } from "@/lib/current-user";

// ---------- Profile ----------

export async function updateProfile(formData: FormData) {
  const userId = await requireUserId();

  const bio = String(formData.get("bio") ?? "").slice(0, 500);
  const location = String(formData.get("location") ?? "").slice(0, 120);
  const role = String(formData.get("role") ?? "SUPPORTER");

  await db.profile.update({
    where: { userId },
    data: { bio, location, role: role as never },
  });

  revalidatePath("/profile");
}

// ---------- Journey feed ----------

export async function createPost(formData: FormData) {
  const userId = await requireUserId();
  const body = String(formData.get("body") ?? "").trim();
  if (!body) return;

  await db.post.create({
    data: { authorId: userId, body: body.slice(0, 2000) },
  });

  revalidatePath("/feed");
}

export async function toggleReaction(postId: string) {
  const userId = await requireUserId();

  const existing = await db.reaction.findUnique({
    where: { postId_userId: { postId, userId } },
  });

  if (existing) {
    await db.reaction.delete({ where: { id: existing.id } });
  } else {
    await db.reaction.create({ data: { postId, userId } });
  }

  revalidatePath("/feed");
}

export async function addComment(postId: string, formData: FormData) {
  const userId = await requireUserId();
  const body = String(formData.get("body") ?? "").trim();
  if (!body) return;

  await db.comment.create({
    data: { postId, authorId: userId, body: body.slice(0, 1000) },
  });

  revalidatePath("/feed");
}

// ---------- Events ----------

export async function createEvent(formData: FormData) {
  const userId = await requireUserId();

  const profile = await db.profile.findUnique({ where: { userId } });
  if (profile?.role !== "STAFF") {
    throw new Error("Only Cues For Cancer staff can post events");
  }

  const title = String(formData.get("title") ?? "").trim().slice(0, 140);
  const description = String(formData.get("description") ?? "").trim().slice(0, 2000);
  const location = String(formData.get("location") ?? "").trim().slice(0, 200);
  const startsAtRaw = String(formData.get("startsAt") ?? "");
  const capacity = Math.max(0, Number(formData.get("capacity") ?? 0) || 0);

  if (!title || !location || !startsAtRaw) return;

  await db.event.create({
    data: {
      title,
      description,
      location,
      capacity,
      startsAt: new Date(startsAtRaw),
      createdById: userId,
    },
  });

  revalidatePath("/events");
  redirect("/events");
}

function generateConfirmationNo() {
  return `CFC-${randomBytes(3).toString("hex").toUpperCase()}`;
}

export async function rsvpToEvent(eventId: string, formData: FormData) {
  const userId = await requireUserId();
  const guests = Math.max(0, Math.min(6, Number(formData.get("guests") ?? 0) || 0));

  await db.rsvp.upsert({
    where: { eventId_userId: { eventId, userId } },
    update: { guests },
    create: {
      eventId,
      userId,
      guests,
      confirmationNo: generateConfirmationNo(),
    },
  });

  revalidatePath("/events");
  revalidatePath(`/events/${eventId}`);
}

export async function cancelRsvp(eventId: string) {
  const userId = await requireUserId();

  await db.rsvp.deleteMany({ where: { eventId, userId } });

  revalidatePath("/events");
  revalidatePath(`/events/${eventId}`);
}

// ---------- Messaging ----------

export async function startConversation(otherUserId: string) {
  const userId = await requireUserId();
  if (otherUserId === userId) throw new Error("Cannot message yourself");

  const existing = await db.conversation.findFirst({
    where: {
      AND: [
        { members: { some: { userId } } },
        { members: { some: { userId: otherUserId } } },
      ],
    },
  });

  if (existing) return existing.id;

  const conversation = await db.conversation.create({
    data: {
      members: {
        create: [{ userId }, { userId: otherUserId }],
      },
    },
  });

  revalidatePath("/messages");
  return conversation.id;
}

export async function sendMessage(conversationId: string, formData: FormData) {
  const userId = await requireUserId();
  const body = String(formData.get("body") ?? "").trim();
  if (!body) return;

  const membership = await db.conversationUser.findUnique({
    where: { conversationId_userId: { conversationId, userId } },
  });
  if (!membership) throw new Error("Not a member of this conversation");

  await db.message.create({
    data: { conversationId, senderId: userId, body: body.slice(0, 2000) },
  });

  await db.conversationUser.update({
    where: { conversationId_userId: { conversationId, userId } },
    data: { lastReadAt: new Date() },
  });

  revalidatePath(`/messages/${conversationId}`);
}

export async function markConversationRead(conversationId: string) {
  const userId = await requireUserId();

  await db.conversationUser.updateMany({
    where: { conversationId, userId },
    data: { lastReadAt: new Date() },
  });
}
