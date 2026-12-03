'use client';
import Link from 'next/link';

// Öffnet zusätzlich die Rangliste im neuen Tab, damit der Text gleich kopiert werden kann (Nutzerwunsch 2026-12-03).
// quelle ist bereits per rankingQuellUrl geprüft; noopener: die fremde Seite bekommt keinen Zugriff auf Jobradar.
export default function EinfuegenLink({ href, quelle }: { href: string; quelle: string }) {
  return <Link href={href} onClick={() => window.open(quelle, '_blank', 'noopener,noreferrer')}>Diese Liste einfügen ↗</Link>;
}
