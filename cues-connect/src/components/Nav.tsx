import Link from "next/link";
import { auth } from "@/lib/auth";
import LogoutButton from "@/components/LogoutButton";

export default async function Nav() {
  const session = await auth();

  return (
    <header className="bg-velvet-night text-white border-b border-white/10">
      <div className="mx-auto max-w-5xl px-4 py-3 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 shrink-0">
          <svg
            width="30"
            height="30"
            viewBox="0 0 32 32"
            fill="none"
            aria-hidden
          >
            <circle cx="16" cy="16" r="15" stroke="url(#g)" strokeWidth="2" />
            <path
              d="M11 20c2-6 4-10 5-10s3 4 5 10"
              stroke="#D4B896"
              strokeWidth="1.6"
              strokeLinecap="round"
              fill="none"
            />
            <defs>
              <linearGradient id="g" x1="0" y1="0" x2="32" y2="32">
                <stop offset="0%" stopColor="#C4A8E0" />
                <stop offset="100%" stopColor="#6B3FA0" />
              </linearGradient>
            </defs>
          </svg>
          <span className="font-display font-bold text-lg leading-tight">
            Cues
            <br />
            Connect
          </span>
        </Link>

        {session?.user ? (
          <nav className="flex items-center gap-5 text-sm font-bold">
            <Link href="/feed" className="hover:text-champagne-gold transition-colors">
              Feed
            </Link>
            <Link href="/events" className="hover:text-champagne-gold transition-colors">
              Events
            </Link>
            <Link href="/messages" className="hover:text-champagne-gold transition-colors">
              Messages
            </Link>
            <Link href="/profile" className="hover:text-champagne-gold transition-colors">
              Profile
            </Link>
            <LogoutButton />
          </nav>
        ) : (
          <nav className="flex items-center gap-3 text-sm font-bold">
            <Link href="/login" className="hover:text-champagne-gold transition-colors">
              Log in
            </Link>
            <Link
              href="/signup"
              className="bg-champagne-gold text-velvet-night px-4 py-1.5 rounded-full hover:brightness-95 transition"
            >
              Join the family
            </Link>
          </nav>
        )}
      </div>
    </header>
  );
}
