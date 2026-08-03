import { createPost } from "@/lib/actions";

export default function PostComposer() {
  return (
    <form
      action={createPost}
      className="bg-white border border-border-rule rounded-2xl p-4 mb-8 flex flex-col gap-3"
    >
      <textarea
        name="body"
        required
        rows={3}
        placeholder="Share an update, a milestone, or a moment from your journey..."
        className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple resize-none"
      />
      <button
        type="submit"
        className="self-end bg-stage-purple text-white font-bold rounded-full px-5 py-2 hover:brightness-110 transition cursor-pointer"
      >
        Post to the family
      </button>
    </form>
  );
}
