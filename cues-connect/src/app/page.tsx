import Link from "next/link";
import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";

export default async function Home() {
  const session = await auth();
  if (session?.user) {
    redirect("/feed");
  }

  return (
    <div>
      <section className="relative overflow-hidden bg-velvet-night text-white">
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0"
          style={{
            background:
              "radial-gradient(circle at 65% 30%, rgba(196,168,224,0.35), transparent 45%), radial-gradient(circle at 30% 70%, rgba(212,184,150,0.18), transparent 40%), radial-gradient(circle at 50% 50%, rgba(107,63,160,0.5), transparent 60%)",
          }}
        />
        <div className="relative mx-auto max-w-5xl px-4 py-24 text-center">
          <p className="uppercase tracking-widest text-xs font-bold text-champagne-gold mb-4">
            Norfolk, Virginia &middot; Cues For Cancer Family
          </p>
          <h1 className="font-display text-4xl sm:text-5xl font-bold mb-6 max-w-3xl mx-auto">
            Inspire Hope. <span className="font-accent italic text-champagne-gold">Transform Lives.</span>
          </h1>
          <p className="text-lavender-mist text-lg max-w-2xl mx-auto mb-10 leading-relaxed">
            Cues Connect is where the Cues For Cancer family finds each other —
            survivors, caregivers, volunteers, and supporters — to share their
            journey, show up for upcoming events, and stay in touch.
          </p>
          <div className="flex items-center justify-center gap-4 flex-wrap">
            <Link
              href="/signup"
              className="bg-champagne-gold text-velvet-night font-bold px-6 py-3 rounded-full hover:brightness-95 transition"
            >
              Join the family
            </Link>
            <Link
              href="/login"
              className="border border-white/40 text-white font-bold px-6 py-3 rounded-full hover:bg-white/10 transition"
            >
              Log in
            </Link>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-5xl px-4 py-16 grid gap-8 sm:grid-cols-3">
        <FeatureCard
          title="Share your journey"
          body="Post updates, photos, and milestones to a feed built for real connection — react and comment to lift each other up."
        />
        <FeatureCard
          title="Never miss an event"
          body="Browse upcoming Cues For Cancer performances and gatherings, and reserve your spot in a couple of clicks."
        />
        <FeatureCard
          title="Message each other"
          body="Reach out directly to someone who's walked a similar path — one-on-one, whenever you're ready."
        />
      </section>

      <section className="bg-soft-curtain border-t border-border-rule">
        <div className="mx-auto max-w-3xl px-4 py-16 text-center">
          <p className="font-accent italic text-2xl text-stage-purple leading-relaxed">
            &ldquo;When the lights go up, something shifts. For one night, the
            weight of a diagnosis becomes shared — and that changes
            everything.&rdquo;
          </p>
        </div>
      </section>
    </div>
  );
}

function FeatureCard({ title, body }: { title: string; body: string }) {
  return (
    <div className="border border-border-rule rounded-2xl p-6 bg-white">
      <h3 className="font-display text-xl text-stage-purple mb-2">{title}</h3>
      <p className="text-mid-gray">{body}</p>
    </div>
  );
}
