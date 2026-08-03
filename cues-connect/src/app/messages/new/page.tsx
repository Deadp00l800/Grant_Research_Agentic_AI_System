import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import { startConversation } from "@/lib/actions";
import RoleBadge from "@/components/RoleBadge";

export default async function NewMessagePage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const members = await db.user.findMany({
    where: { id: { not: session.user.id } },
    include: { profile: true },
    orderBy: { name: "asc" },
  });

  async function startAndRedirect(formData: FormData) {
    "use server";
    const otherUserId = String(formData.get("userId"));
    const conversationId = await startConversation(otherUserId);
    redirect(`/messages/${conversationId}`);
  }

  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <h1 className="font-display text-3xl text-stage-purple mb-1">
        Member directory
      </h1>
      <p className="text-mid-gray mb-8">
        Reach out to someone in the Cues For Cancer family.
      </p>

      {members.length === 0 ? (
        <p className="text-mid-gray text-center py-12">
          No other members have joined yet.
        </p>
      ) : (
        <div className="flex flex-col gap-3">
          {members.map((member) => (
            <div
              key={member.id}
              className="bg-white border border-border-rule rounded-2xl p-4 flex items-center justify-between gap-4"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 shrink-0 rounded-full bg-lavender-mist flex items-center justify-center font-display text-stage-purple">
                  {member.name.charAt(0).toUpperCase()}
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="font-bold text-velvet-night truncate">
                      {member.name}
                    </p>
                    {member.profile && <RoleBadge role={member.profile.role} />}
                  </div>
                  {member.profile?.location && (
                    <p className="text-sm text-mid-gray">{member.profile.location}</p>
                  )}
                </div>
              </div>
              <form action={startAndRedirect}>
                <input type="hidden" name="userId" value={member.id} />
                <button
                  type="submit"
                  className="bg-stage-purple text-white font-bold text-sm px-4 py-2 rounded-full hover:brightness-110 transition cursor-pointer shrink-0"
                >
                  Message
                </button>
              </form>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
