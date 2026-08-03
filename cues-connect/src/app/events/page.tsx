import Link from "next/link";
import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import { oneDayAgo } from "@/lib/format";

export default async function EventsPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const [profile, events] = await Promise.all([
    db.profile.findUnique({ where: { userId: session.user.id } }),
    db.event.findMany({
      where: { startsAt: { gte: oneDayAgo() } },
      orderBy: { startsAt: "asc" },
      include: { rsvps: { select: { userId: true, guests: true } } },
    }),
  ]);

  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <div className="flex items-center justify-between mb-1 flex-wrap gap-2">
        <h1 className="font-display text-3xl text-stage-purple">
          Upcoming events
        </h1>
        {profile?.role === "STAFF" && (
          <Link
            href="/events/new"
            className="bg-champagne-gold text-velvet-night font-bold text-sm px-4 py-2 rounded-full hover:brightness-95 transition"
          >
            + Post an event
          </Link>
        )}
      </div>
      <p className="text-mid-gray mb-8">
        Reserve your spot at a Cues For Cancer performance or gathering.
      </p>

      {events.length === 0 ? (
        <p className="text-mid-gray text-center py-12">
          No upcoming events yet — check back soon.
        </p>
      ) : (
        <div className="flex flex-col gap-4">
          {events.map((event) => {
            const attendees = event.rsvps.reduce((sum, r) => sum + 1 + r.guests, 0);
            const iAmGoing = event.rsvps.some((r) => r.userId === session.user.id);
            const full = event.capacity > 0 && attendees >= event.capacity;

            return (
              <Link
                key={event.id}
                href={`/events/${event.id}`}
                className="bg-white border border-border-rule rounded-2xl p-5 flex items-center justify-between gap-4 hover:border-stage-purple transition-colors"
              >
                <div>
                  <p className="text-xs font-bold uppercase tracking-wide text-champagne-gold mb-1">
                    {event.startsAt.toLocaleDateString("en-US", {
                      weekday: "short",
                      month: "short",
                      day: "numeric",
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </p>
                  <h3 className="font-display text-xl text-velvet-night">
                    {event.title}
                  </h3>
                  <p className="text-mid-gray text-sm">{event.location}</p>
                </div>
                <div className="text-right shrink-0">
                  {iAmGoing && (
                    <span className="block text-xs font-bold text-stage-purple mb-1">
                      You&apos;re going
                    </span>
                  )}
                  <span className="text-sm text-mid-gray">
                    {attendees}
                    {event.capacity > 0 ? ` / ${event.capacity}` : ""} attending
                  </span>
                  {full && !iAmGoing && (
                    <span className="block text-xs font-bold text-red-600 mt-1">
                      Full
                    </span>
                  )}
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
