import { redirect, notFound } from "next/navigation";
import Link from "next/link";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import { rsvpToEvent, cancelRsvp } from "@/lib/actions";

export default async function EventDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const event = await db.event.findUnique({
    where: { id },
    include: {
      rsvps: { include: { user: { select: { name: true } } } },
      createdBy: { select: { name: true } },
    },
  });

  if (!event) notFound();

  const myRsvp = event.rsvps.find((r) => r.userId === session.user.id);
  const attendees = event.rsvps.reduce((sum, r) => sum + 1 + r.guests, 0);
  const full = event.capacity > 0 && attendees >= event.capacity && !myRsvp;
  const rsvpWithId = rsvpToEvent.bind(null, event.id);
  const cancelWithId = cancelRsvp.bind(null, event.id);

  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <Link href="/events" className="text-sm text-stage-purple font-bold">
        &larr; All events
      </Link>

      <p className="text-xs font-bold uppercase tracking-wide text-champagne-gold mt-4 mb-1">
        {event.startsAt.toLocaleDateString("en-US", {
          weekday: "long",
          month: "long",
          day: "numeric",
          year: "numeric",
          hour: "numeric",
          minute: "2-digit",
        })}
      </p>
      <h1 className="font-display text-3xl text-velvet-night mb-2">
        {event.title}
      </h1>
      <p className="text-mid-gray mb-6">{event.location}</p>

      {event.description && (
        <p className="text-velvet-night whitespace-pre-wrap mb-8">
          {event.description}
        </p>
      )}

      <div className="bg-white border border-border-rule rounded-2xl p-5">
        <p className="text-sm text-mid-gray mb-4">
          {attendees}
          {event.capacity > 0 ? ` / ${event.capacity}` : ""} attending
          {event.rsvps.length > 0 && (
            <>
              {" "}
              &middot;{" "}
              {event.rsvps
                .slice(0, 5)
                .map((r) => r.user.name)
                .join(", ")}
              {event.rsvps.length > 5 ? ` and ${event.rsvps.length - 5} more` : ""}
            </>
          )}
        </p>

        {myRsvp ? (
          <div className="flex flex-col gap-3">
            <div className="bg-soft-curtain border border-champagne-gold rounded-xl p-4">
              <p className="font-bold text-stage-purple">You&apos;re going! 🎟️</p>
              <p className="text-sm text-mid-gray">
                Confirmation:{" "}
                <span className="font-mono font-bold text-velvet-night">
                  {myRsvp.confirmationNo}
                </span>
              </p>
              <p className="text-sm text-mid-gray">
                Party size: {1 + myRsvp.guests}{" "}
                {myRsvp.guests > 0 ? `(you + ${myRsvp.guests} guest${myRsvp.guests > 1 ? "s" : ""})` : "(just you)"}
              </p>
            </div>
            <form action={cancelWithId}>
              <button
                type="submit"
                className="text-sm font-bold text-red-600 hover:underline cursor-pointer"
              >
                Cancel my RSVP
              </button>
            </form>
          </div>
        ) : full ? (
          <p className="font-bold text-red-600">This event is full.</p>
        ) : (
          <form action={rsvpWithId} className="flex items-end gap-3 flex-wrap">
            <label className="flex flex-col gap-1">
              <span className="text-sm font-bold text-velvet-night">
                Bringing guests?
              </span>
              <select
                name="guests"
                defaultValue={0}
                className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
              >
                {[0, 1, 2, 3, 4].map((n) => (
                  <option key={n} value={n}>
                    {n} guest{n === 1 ? "" : "s"}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="submit"
              className="bg-stage-purple text-white font-bold rounded-full px-6 py-2.5 hover:brightness-110 transition cursor-pointer"
            >
              Reserve my spot
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
