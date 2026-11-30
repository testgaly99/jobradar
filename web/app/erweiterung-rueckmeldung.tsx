'use client';
import {useEffect} from 'react';
import {useRouter} from 'next/navigation';
export default function ErweiterungRueckmeldung(){
  const router=useRouter();
  useEffect(()=>{const neu=()=>router.refresh();window.addEventListener('jobradar:bewerben-geaendert',neu);return()=>window.removeEventListener('jobradar:bewerben-geaendert',neu);},[router]);
  return null;
}
