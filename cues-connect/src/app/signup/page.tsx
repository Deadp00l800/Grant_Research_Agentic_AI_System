"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { signIn } from "next-auth/react";

const ROLE_OPTIONS = [
  { value: "SURVIVOR", label: "Survivor" },
  { value: "CAREGIVER", label: "Caregiver" },
  { value: "SUPPORTER", label: "Supporter" },
  { value: "VOLUNTEER", label: "Volunteer" },
  { value: "STAFF", label: "Staff" },
];

export default function SignupPage() {
  const router = useRouter();
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    role: "SUPPORTER",
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const res = await fetch("/api/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const data = await res.json();

      if (!res.ok) {
        setError(data.error ?? "Something went wrong");
        setLoading(false);
        return;
      }

      const signInResult = await signIn("credentials", {
        email: form.email,
        password: form.password,
        redirect: false,
      });

      if (signInResult?.error) {
        setError("Account created — please log in.");
        router.push("/login");
        return;
      }

      router.push("/feed");
      router.refresh();
    } catch {
      setError("Something went wrong. Please try again.");
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <h1 className="font-display text-3xl text-stage-purple mb-2">
        Join the family
      </h1>
      <p className="text-mid-gray mb-8">
        Create your Cues Connect profile to meet others on the journey, share
        your story, and find upcoming events.
      </p>

      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">Name</span>
          <input
            required
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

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
            minLength={8}
            value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          />
        </label>

        <label className="flex flex-col gap-1">
          <span className="text-sm font-bold text-velvet-night">
            I&apos;m joining as a...
          </span>
          <select
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
            className="border border-border-rule rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-stage-purple"
          >
            {ROLE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </label>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          type="submit"
          disabled={loading}
          className="mt-2 bg-stage-purple text-white font-bold rounded-full py-2.5 hover:brightness-110 transition disabled:opacity-60 cursor-pointer"
        >
          {loading ? "Creating your profile..." : "Create my profile"}
        </button>
      </form>

      <p className="mt-6 text-sm text-mid-gray">
        Already part of the family?{" "}
        <Link href="/login" className="text-stage-purple font-bold">
          Log in
        </Link>
      </p>
    </div>
  );
}
