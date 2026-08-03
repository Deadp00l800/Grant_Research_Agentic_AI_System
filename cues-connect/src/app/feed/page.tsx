import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { db } from "@/lib/db";
import PostComposer from "@/components/PostComposer";
import PostCard from "@/components/PostCard";

export default async function FeedPage() {
  const session = await auth();
  if (!session?.user?.id) redirect("/login");

  const posts = await db.post.findMany({
    orderBy: { createdAt: "desc" },
    take: 50,
    include: {
      author: { include: { profile: true } },
      reactions: { select: { userId: true } },
      comments: {
        orderBy: { createdAt: "asc" },
        include: { author: { select: { name: true } } },
      },
    },
  });

  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <h1 className="font-display text-3xl text-stage-purple mb-1">
        The journey feed
      </h1>
      <p className="text-mid-gray mb-6">
        Stories, milestones, and moments from the Cues For Cancer family.
      </p>

      <PostComposer />

      {posts.length === 0 ? (
        <p className="text-mid-gray text-center py-12">
          No posts yet — be the first to share something with the family.
        </p>
      ) : (
        posts.map((post) => (
          <PostCard key={post.id} post={post} currentUserId={session.user.id} />
        ))
      )}
    </div>
  );
}
