import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import { createEvent } from "@/lib/actions";

export default async function NewEventPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const profile = await db.profile.findUnique({ where: { userId: session.user.id } });
  if (profile?.role !== "STAFF") redirect("/events");

  return (
    <div className="mx-auto max-w-xl px-4 py-12">
      <h1 className="font-display text-3xl text-stage-purple mb-1">
        Post a new event
      </h1>
      <p className="text-mid-gray mb-8">
        This will appear on the community events page for the family to RSVP to.
      </p>

      <form action={createEvent} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Title</span>
          <input
            name="title"
            required
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Date &amp; time</span>
          <input
            type="datetime-local"
            name="startsAt"
            required
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Location</span>
          <input
            name="location"
            required
            placeholder="Norfolk, VA"
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">
            Capacity (0 = unlimited)
          </span>
          <input
            type="number"
            name="capacity"
            min={0}
            defaultValue={0}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Description</span>
          <textarea
            name="description"
            rows={5}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <button
          type="submit"
          className="mt-2 bg-stage-purple text-white font-bold rounded-full py-2.5 hover:brightness-110 transition cursor-pointer"
        >
          Publish event
        </button>
      </form>
    </div>
  );
}
