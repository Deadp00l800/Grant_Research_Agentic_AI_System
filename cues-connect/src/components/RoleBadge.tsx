import { roleLabel } from "@/lib/roles";

export default function RoleBadge({ role }: { role: string }) {
  return (
    <span className="inline-block text-xs font-bold uppercase tracking-wide bg-lavender-mist/40 text-stage-purple px-2 py-0.5 rounded-full">
      {roleLabel(role)}
    </span>
  );
}
