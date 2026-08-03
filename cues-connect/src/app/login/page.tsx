"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { signIn } from "next-auth/react";

export default function LoginPage() {
  const router = useRouter();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const result = await signIn("credentials", {
      email: form.email,
      password: form.password,
      redirect: false,
    });

    if (result?.error) {
      setError("Incorrect email or password.");
      setLoading(false);
      return;
    }

    router.push("/feed");
    router.refresh();
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <h1 className="font-display text-3xl text-stage-purple mb-2">
        Welcome back
      </h1>
      <p className="text-mid-gray mb-8">
        Log in to reconnect with the Cues For Cancer community.
      </p>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Email</span>
          <input
            required
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Password</span>
          <input
            required
            type="password"
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          type="submit"
          disabled={loading}
          className="mt-2 bg-stage-purple text-white font-bold rounded-full py-2.5 hover:brightness-110 transition disabled:opacity-60 cursor-pointer"
        >
          {loading ? "Logging in..." : "Log in"}
        </button>
      </form>

      <p className="mt-6 text-sm text-mid-gray">
        New here?{" "}
        <Link href="/signup" className="text-stage-purple font-bold">
          Join the family
        </Link>
      </p>
    </div>
  );
}
