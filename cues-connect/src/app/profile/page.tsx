import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import { updateProfile } from "@/lib/actions";
import { ROLE_LABELS } from "@/lib/roles";

export default async function ProfilePage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const user = await db.user.findUnique({
    where: { id: session.user.id },
    include: { profile: true },
  });

  if (!user || !user.profile) redirect("/login");

  return (
    <div className="mx-auto max-w-xl px-4 py-12">
      <h1 className="font-display text-3xl text-stage-purple mb-1">
        Your profile
      </h1>
      <p className="text-mid-gray mb-8">
        This is how the Cues For Cancer family sees you.
      </p>

      <div className="flex items-center gap-4 mb-8">
        <div className="w-16 h-16 rounded-full bg-lavender-mist flex items-center justify-center font-display text-2xl text-stage-purple">
          {user.name.charAt(0).toUpperCase()}
        </div>
        <div>
          <p className="font-bold text-lg text-velvet-night">{user.name}</p>
          <p className="text-mid-gray text-sm">{user.email}</p>
        </div>
      </div>

      <form action={updateProfile} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">
            I&apos;m here as a...
          </span>
          <select
            name="role"
            defaultValue={user.profile.role}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          >
            {Object.entries(ROLE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Location</span>
          <input
            name="location"
            defaultValue={user.profile.location}
            placeholder="Norfolk, VA"
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">
            Your story
          </span>
          <textarea
            name="bio"
            rows={5}
            defaultValue={user.profile.bio}
            placeholder="Share a bit about your journey with the community..."
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <button
          type="submit"
          className="mt-2 bg-stage-purple text-white font-bold rounded-full py-2.5 hover:brightness-110 transition cursor-pointer"
        >
          Save profile
        </button>
      </form>
    </div>
  );
}
