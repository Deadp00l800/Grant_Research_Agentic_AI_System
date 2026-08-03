import Link from "next/link";
import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import { timeAgo } from "@/lib/format";

export default async function MessagesPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");
  const userId = session.user.id;

  const memberships = await db.conversationUser.findMany({
    where: { userId },
    include: {
      conversation: {
        include: {
          members: { include: { user: { select: { id: true, name: true } } } },
          messages: { orderBy: { createdAt: "desc" }, take: 1 },
        },
      },
    },
  });

  const conversations = memberships
    .map((m) => {
      const other = m.conversation.members.find((mem) => mem.userId !== userId);
      const lastMessage = m.conversation.messages[0];
      const unread = lastMessage && lastMessage.createdAt > m.lastReadAt;
      return {
        id: m.conversation.id,
        otherName: other?.user.name ?? "Unknown member",
        lastMessage,
        unread,
        sortAt: lastMessage?.createdAt ?? m.conversation.id,
      };
    })
    .sort((a, b) => {
      const at = a.lastMessage?.createdAt?.getTime() ?? 0;
      const bt = b.lastMessage?.createdAt?.getTime() ?? 0;
      return bt - at;
    });

  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <div className="flex items-center justify-between mb-1">
        <h1 className="font-display text-3xl text-stage-purple">Messages</h1>
        <Link
          href="/messages/new"
          className="bg-champagne-gold text-velvet-night font-bold text-sm px-4 py-2 rounded-full hover:brightness-95 transition"
        >
          + New message
        </Link>
      </div>
      <p className="text-mid-gray mb-8">
        Private conversations with members of the community.
      </p>

      {conversations.length === 0 ? (
        <p className="text-mid-gray text-center py-12">
          No conversations yet. Start one from the member directory.
        </p>
      ) : (
        <div className="flex flex-col gap-3">
          {conversations.map((c) => (
            <Link
              key={c.id}
              href={`/messages/${c.id}`}
              className="bg-white border border-border-rule rounded-2xl p-4 flex items-center justify-between gap-4 hover:border-stage-purple transition-colors"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 shrink-0 rounded-full bg-lavender-mist flex items-center justify-center font-display text-stage-purple">
                  {c.otherName.charAt(0).toUpperCase()}
                </div>
                <div className="min-w-0">
                  <p className="font-bold text-velvet-night">{c.otherName}</p>
                  <p className="text-sm text-mid-gray truncate">
                    {c.lastMessage?.body ?? "Say hello..."}
                  </p>
                </div>
              </div>
              <div className="flex flex-col items-end shrink-0">
                {c.lastMessage && (
                  <span className="text-xs text-mid-gray">
                    {timeAgo(c.lastMessage.createdAt)}
                  </span>
                )}
                {c.unread && (
                  <span className="mt-1 w-2 h-2 rounded-full bg-champagne-gold" />
                )}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
