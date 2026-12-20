"use client";
import Link, { useLinkStatus } from "next/link";

// Name der gespeicherten Suche; solange die Seite wechselt, ist er gedimmt (useLinkStatus muss unterhalb von Link stehen).
function Name({ text }: { text: string }) {
  const { pending } = useLinkStatus();
  return <span className="such-link-name" data-pending={pending || undefined} aria-busy={pending}>{text}</span>;
}

export default function SuchLink({ href, name }: { href: string; name: string }) {
  return <Link href={href}><Name text={name} /></Link>;
}
