"use client";

import { signOut } from "next-auth/react";

export default function LogoutButton() {
  return (
    <button
      onClick={() => signOut({ callbackUrl: "/" })}
      className="text-sm font-bold text-white/90 hover:text-white transition-colors cursor-pointer"
    >
      Log out
    </button>
  );
}
