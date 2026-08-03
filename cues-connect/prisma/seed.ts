import "dotenv/config";
import bcrypt from "bcryptjs";
import { randomBytes } from "crypto";
import { PrismaClient } from "../src/generated/prisma/client";
import { PrismaBetterSqlite3 } from "@prisma/adapter-better-sqlite3";

const url = (process.env.DATABASE_URL ?? "file:./dev.db").replace(/^file:/, "");
const db = new PrismaClient({ adapter: new PrismaBetterSqlite3({ url }) });

const DEMO_PASSWORD = "CuesDemo2026!";

function confirmationNo() {
  return `CFC-${randomBytes(3).toString("hex").toUpperCase()}`;
}

function daysFromNow(days: number, hour: number, minute = 0) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  d.setHours(hour, minute, 0, 0);
  return d;
}

async function main() {
  const passwordHash = await bcrypt.hash(DEMO_PASSWORD, 10);

  const [darrell, maria, james, priya, retta] = await Promise.all([
    db.user.create({
      data: {
        name: "Darrell Wood",
        email: "darrell@cuesforcancer.org",
        passwordHash,
        profile: {
          create: {
            role: "STAFF",
            location: "Norfolk, VA",
            bio: "Founder & Executive Director of Cues For Cancer. Believer in the power of the arts to heal.",
          },
        },
      },
    }),
    db.user.create({
      data: {
        name: "Maria Alvarez",
        email: "maria@example.com",
        passwordHash,
        profile: {
          create: {
            role: "SURVIVOR",
            location: "Norfolk, VA",
            bio: "Two years out from treatment. Singer, coffee enthusiast, still figuring out the 'new normal' — one cue at a time.",
          },
        },
      },
    }),
    db.user.create({
      data: {
        name: "James Whitfield",
        email: "james@example.com",
        passwordHash,
        profile: {
          create: {
            role: "CAREGIVER",
            location: "Virginia Beach, VA",
            bio: "Caring for my wife through her journey. Grateful for this community more than words can say.",
          },
        },
      },
    }),
    db.user.create({
      data: {
        name: "Priya Natarajan",
        email: "priya@example.com",
        passwordHash,
        profile: {
          create: {
            role: "VOLUNTEER",
            location: "Chesapeake, VA",
            bio: "Backstage volunteer and hype woman for every Cues For Cancer show. Ask me about ticket ushering!",
          },
        },
      },
    }),
    db.user.create({
      data: {
        name: "Retta Simmons",
        email: "retta@example.com",
        passwordHash,
        profile: {
          create: {
            role: "SUPPORTER",
            location: "Norfolk, VA",
            bio: "Neighbor, donor, and proud member of the Cues For Cancer family.",
          },
        },
      },
    }),
  ]);

  // ---------- Events ----------
  const showcase = await db.event.create({
    data: {
      title: "An Evening of Song & Story",
      description:
        "Our signature performance night — survivors, caregivers, and local artists share the stage for an evening of music, spoken word, and community. Doors open 30 minutes before showtime.",
      location: "Norfolk, VA",
      startsAt: daysFromNow(14, 19),
      capacity: 120,
      createdById: darrell.id,
    },
  });

  const caregiversCircle = await db.event.create({
    data: {
      title: "Caregivers Circle: Community Support Meetup",
      description:
        "A relaxed, judgment-free gathering for caregivers to swap stories, resources, and a little bit of hope over coffee.",
      location: "Virginia Beach, VA",
      startsAt: daysFromNow(7, 18, 30),
      capacity: 30,
      createdById: darrell.id,
    },
  });

  const openMic = await db.event.create({
    data: {
      title: "Spotlight Sessions: Open Mic for Survivors",
      description:
        "Grab the mic and share whatever moves you — a song, a poem, a story. No experience necessary, just courage.",
      location: "Chesapeake, VA",
      startsAt: daysFromNow(21, 19),
      capacity: 60,
      createdById: darrell.id,
    },
  });

  await db.rsvp.createMany({
    data: [
      { eventId: showcase.id, userId: maria.id, guests: 1, confirmationNo: confirmationNo() },
      { eventId: showcase.id, userId: james.id, guests: 0, confirmationNo: confirmationNo() },
      { eventId: showcase.id, userId: priya.id, guests: 2, confirmationNo: confirmationNo() },
      { eventId: caregiversCircle.id, userId: james.id, guests: 0, confirmationNo: confirmationNo() },
      { eventId: caregiversCircle.id, userId: retta.id, guests: 1, confirmationNo: confirmationNo() },
      { eventId: openMic.id, userId: maria.id, guests: 0, confirmationNo: confirmationNo() },
    ],
  });

  // ---------- Journey feed ----------
  const post1 = await db.post.create({
    data: {
      authorId: maria.id,
      body: "Two years clean today. Two. Years. I still catch myself holding my breath at checkups, but I made it to my daughter's recital last night and cried happy tears instead of scared ones. Thank you to everyone in this community who reminded me it's okay to feel both at once. 💜",
      createdAt: daysFromNow(-1, 9),
    },
  });

  const post2 = await db.post.create({
    data: {
      authorId: james.id,
      body: "Some days caregiving feels like learning a language nobody warned you you'd need to speak fluently by tomorrow morning. Today was a good day though — she laughed at my terrible cooking instead of just tolerating it. I'll take it.",
      createdAt: daysFromNow(-2, 20),
    },
  });

  const post3 = await db.post.create({
    data: {
      authorId: priya.id,
      body: "Ushering at last month's show reminded me why I show up every time — watched a mom and her teenage son slow dance in the aisle during the closing number. This community is something else.",
      createdAt: daysFromNow(-4, 15),
    },
  });

  await db.reaction.createMany({
    data: [
      { postId: post1.id, userId: james.id },
      { postId: post1.id, userId: priya.id },
      { postId: post1.id, userId: retta.id },
      { postId: post1.id, userId: darrell.id },
      { postId: post2.id, userId: maria.id },
      { postId: post2.id, userId: retta.id },
      { postId: post3.id, userId: maria.id },
      { postId: post3.id, userId: james.id },
      { postId: post3.id, userId: darrell.id },
    ],
  });

  await db.comment.createMany({
    data: [
      { postId: post1.id, authorId: retta.id, body: "This made me tear up at my desk. So proud of you, Maria. 💜" },
      { postId: post1.id, authorId: darrell.id, body: "This is exactly why we do this. Congratulations!" },
      { postId: post2.id, authorId: maria.id, body: "The good days count double. Sending you strength, James." },
      { postId: post3.id, authorId: james.id, body: "Okay now I'm tearing up too. See you at the next show, Priya." },
    ],
  });

  // ---------- Messages ----------
  const conversation = await db.conversation.create({
    data: {
      members: { create: [{ userId: maria.id }, { userId: james.id }] },
    },
  });

  await db.message.createMany({
    data: [
      {
        conversationId: conversation.id,
        senderId: james.id,
        body: "Hey Maria — saw your post about the two year mark. Congratulations, truly.",
        createdAt: daysFromNow(-1, 10),
      },
      {
        conversationId: conversation.id,
        senderId: maria.id,
        body: "Thank you James, that means a lot. How's she doing this week?",
        createdAt: daysFromNow(-1, 10, 15),
      },
      {
        conversationId: conversation.id,
        senderId: james.id,
        body: "Good week, actually. We're coming to the Song & Story night — hoping to finally meet in person!",
        createdAt: daysFromNow(-1, 10, 20),
      },
    ],
  });

  console.log("Seed complete. Demo accounts (password: %s):", DEMO_PASSWORD);
  for (const u of [darrell, maria, james, priya, retta]) {
    console.log(`  - ${u.email}`);
  }
}

main()
  .catch((err) => {
    console.error(err);
    process.exitCode = 1;
  })
  .finally(async () => {
    await db.$disconnect();
  });
