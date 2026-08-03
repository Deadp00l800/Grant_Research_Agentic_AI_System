export const ROLE_LABELS: Record<string, string> = {
  SURVIVOR: "Survivor",
  CAREGIVER: "Caregiver",
  SUPPORTER: "Supporter",
  VOLUNTEER: "Volunteer",
  STAFF: "Staff",
};

export function roleLabel(role: string) {
  return ROLE_LABELS[role] ?? role;
}
