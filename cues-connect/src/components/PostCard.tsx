import { toggleReaction, addComment } from "@/lib/actions";
import { timeAgo } from "@/lib/format";
import RoleBadge from "@/components/RoleBadge";

type PostCardProps = {
  post: {
    id: string;
    body: string;
    createdAt: Date;
    author: { id: string; name: string; profile: { role: string } | null };
    reactions: { userId: string }[];
    comments: {
      id: string;
      body: string;
      createdAt: Date;
      author: { name: string };
    }[];
  };
  currentUserId: string;
};

export default function PostCard({ post, currentUserId }: PostCardProps) {
  const hasReacted = post.reactions.some((r) => r.userId === currentUserId);
  const reactWithId = toggleReaction.bind(null, post.id);
  const commentWithId = addComment.bind(null, post.id);

  return (
    <article className="bg-white border border-border-rule rounded-2xl p-5 mb-5">
      <div className="flex items-center gap-3 mb-3">
        <div className="w-10 h-10 rounded-full bg-lavender-mist flex items-center justify-center font-display text-stage-purple">
          {post.author.name.charAt(0).toUpperCase()}
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="font-bold text-velvet-night">{post.author.name}</span>
            {post.author.profile && <RoleBadge role={post.author.profile.role} />}
          </div>
          <span className="text-xs text-mid-gray">{timeAgo(post.createdAt)}</span>
        </div>
      </div>

      <p className="text-velvet-night whitespace-pre-wrap mb-4">{post.body}</p>

      <div className="flex items-center gap-4 border-t border-border-rule pt-3">
        <form action={reactWithId}>
          <button
            type="submit"
            className={`flex items-center gap-1.5 text-sm font-bold cursor-pointer transition-colors ${
              hasReacted ? "text-champagne-gold" : "text-mid-gray hover:text-champagne-gold"
            }`}
          >
            <span>{hasReacted ? "♥" : "♡"}</span>
            <span>
              {post.reactions.length}{" "}
              {post.reactions.length === 1 ? "heart" : "hearts"}
            </span>
          </button>
        </form>
        <span className="text-sm text-mid-gray">
          {post.comments.length}{" "}
          {post.comments.length === 1 ? "comment" : "comments"}
        </span>
      </div>

      {post.comments.length > 0 && (
        <ul className="mt-3 flex flex-col gap-2">
          {post.comments.map((c) => (
            <li key={c.id} className="bg-soft-curtain rounded-lg px-3 py-2 text-sm">
              <span className="font-bold text-velvet-night">{c.author.name}</span>{" "}
              <span className="text-velvet-night">{c.body}</span>
            </li>
          ))}
        </ul>
      )}

      <form action={commentWithId} className="mt-3 flex gap-2">
        <input
          name="body"
          required
          placeholder="Write a supportive comment..."
          className="flex-1 border border-border-rule rounded-full px-4 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-stage-purple"
        />
        <button
          type="submit"
          className="text-sm font-bold text-stage-purple hover:brightness-110 cursor-pointer"
        >
          Reply
        </button>
      </form>
    </article>
  );
}
