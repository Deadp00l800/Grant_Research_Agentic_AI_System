# Cues Connect

A community space for the **Cues For Cancer** family — survivors, caregivers, volunteers, staff, and supporters — to find each other, share their journey, RSVP to events, and message one another directly. Built as a niche, purpose-built alternative to posting in a generic Facebook group.

> *Inspire Hope. Transform Lives.*

## Why this exists

Cues For Cancer already brings people together through performances and events. Cues Connect gives that community a home *between* events — a place to post an update, see what's coming up, reserve a spot, and reach out to someone who's walked a similar path, without it getting lost in a general-purpose social feed.

## Features

- **Journey feed** — members post updates, react with a heart, and comment in support.
- **Events & RSVP** — browse upcoming Cues For Cancer events and reserve a spot (with guest count), getting a confirmation code back. Staff members can publish new events.
- **Direct messaging** — a member directory to start 1:1 conversations, with near-real-time delivery (polling every few seconds).
- **Profiles** — each member sets their role in the community (survivor, caregiver, supporter, volunteer, staff), location, and a short bio.
- **Real accounts** — full signup/login with hashed passwords, not a demo-only shell. Seeded with realistic sample members so it feels alive on first run, but works with genuine new sign-ups too.

## Tech stack

- **Next.js 16** (App Router, Turbopack, Server Actions) + TypeScript
- **Prisma 7** + SQLite (via `better-sqlite3` driver adapter) for the database
- **Auth.js (NextAuth v5)** with a Credentials provider (bcrypt-hashed passwords, JWT sessions)
- **Tailwind CSS v4**, themed with the official Cues For Cancer brand palette and typography (Playfair Display + Lato, Stage Purple / Champagne Gold / Lavender Mist)

SQLite is intentional for this build — zero external services to configure, so anyone can clone and run it in under a minute. Swapping the Prisma datasource/adapter for Postgres (e.g. via `@prisma/adapter-pg`) is a small, contained change if this moves toward production.

## Getting started

```bash
npm install
cp .env.example .env        # then set your own AUTH_SECRET (see comment in the file)
npx prisma generate         # generates the Prisma client
npx prisma migrate deploy   # creates the SQLite database
npm run seed                # populates realistic demo data
npm run dev
```

Visit `http://localhost:3000`.

### Demo accounts

Seeded by `npm run seed`, password for all of them: **`CuesDemo2026!`**

| Email | Role |
|---|---|
| `darrell@cuesforcancer.org` | Staff (can publish events) |
| `maria@example.com` | Survivor |
| `james@example.com` | Caregiver |
| `priya@example.com` | Volunteer |
| `retta@example.com` | Supporter |

Or just sign up as a new member — real accounts work from the start.

### Other scripts

```bash
npm run build      # production build
npm run start       # run the production build
npm run lint        # ESLint
npm run db:reset    # wipe and re-seed the database
```

## Project structure

```
src/
  app/                # routes (App Router)
    feed/              journey feed
    events/            event list, detail + RSVP, staff "new event" form
    messages/           conversation list, thread, member directory
    profile/            edit your own profile
    signup/ login/       auth pages
    api/                 NextAuth handler, signup, polling message endpoint
  components/          shared UI (Nav, Footer, PostCard, MessageThread, ...)
  lib/                 db client, auth config, server actions, formatting helpers
prisma/
  schema.prisma        data model
  seed.ts              demo data
```

Most mutations (posting, reacting, commenting, RSVPing, publishing events) are **Server Actions** in `src/lib/actions.ts` — no separate REST layer needed. Direct messaging uses a small polling API route (`/api/conversations/[id]/messages`) since it needs faster, client-driven updates than a full page action provides.

## Show your work

Suggested walkthrough for a build-journey video/deck:

1. **The gap** — Cues For Cancer's community currently connects through one-off event pages and a general Facebook group; nothing purpose-built for *ongoing* connection between events.
2. **The idea** — a small, focused "family network": journey feed, events/RSVP, messaging. Not trying to be Facebook — trying to be the one thing a niche nonprofit community actually needs.
3. **Live demo** — sign up as a new member on camera, post to the feed, RSVP to an event and show the confirmation code, message another member and get a reply.
4. **Craftsmanship** — mention it's a real full-stack app (real auth, real database, passes a production build) and not a static mockup.
5. **What's next** — photo uploads, push notifications for RSVPs/messages, and a Postgres-backed production deployment.

## Roadmap / not in scope for this build

- Photo/image uploads on posts and profiles (currently text-only)
- Email notifications
- Real payment processing for ticketed events (RSVPs are free reservations by design)
- Postgres/production hosting setup
