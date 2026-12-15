'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { LogOut, Search, X } from 'lucide-react';
import { NAV } from '@/lib/nav';
import { logout } from '@/lib/auth';
import { applicationsService } from '@/lib/api/services/applications';
import type { Role } from '@/types';
import { FlagMark } from './FlagMark';

export function Sidebar({ role, open, onClose }: { role:Role; open:boolean; onClose:()=>void }) {
  const path = usePathname();
  const [pendingCount, setPendingCount] = useState(0);
  useEffect(() => {
    if (role === 'administrator') applicationsService.list().then((page) => setPendingCount(page.pending_count)).catch(() => setPendingCount(0));
  }, [role, path]);
  const items = role === 'litigant' ? [] : NAV[role];
  return <><div onClick={onClose} className={`fixed inset-0 z-30 bg-slate-950/40 md:hidden ${open ? '' : 'hidden'}`} />
    <aside className={`fixed inset-y-0 left-0 z-40 flex w-[240px] flex-col bg-navy text-white transition-transform md:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
      <div className="flex h-[76px] items-center gap-3 border-b border-white/10 px-5"><FlagMark className="!h-6 !w-[34px]"/><div className="text-[13px] font-bold leading-[1.3]">Republic of Rwanda<br/>Gasabo Primary Court</div><button onClick={onClose} aria-label="Close navigation" className="ml-auto md:hidden"><X size={18}/></button></div>
      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-6">{items.map((item) => { const Icon = item.icon; const active = path === item.href || (item.href === '/cases' && /^\/cases\/\d+(\/|$)/.test(path)) || (item.href !== '/cases' && path.startsWith(item.href + '/')); return <Link key={item.href} href={item.href} onClick={onClose} className={`relative flex min-h-11 items-center gap-3 rounded-r-md px-3 text-sm ${active ? 'bg-navy-active font-semibold text-white before:absolute before:inset-y-0 before:left-[-12px] before:w-1 before:bg-flag-yellow' : 'text-blue-100/80 hover:bg-white/10'}`}><Icon size={18} strokeWidth={1.8}/>{item.label}{item.href === '/account-approvals' && pendingCount > 0 && <span className="ml-auto rounded-full bg-flag-yellow px-2 py-0.5 text-xs font-bold text-navy">{pendingCount}</span>}</Link>; })}</nav>
      <div className="border-t border-white/10 p-3"><Link href="/track" className="flex h-10 items-center gap-3 rounded-md px-3 text-sm text-blue-100/80 hover:bg-white/10"><Search size={17}/> Track a case</Link><button onClick={async () => { await logout(); window.location.href = '/login'; }} className="flex h-10 w-full items-center gap-3 rounded-md px-3 text-left text-sm text-blue-100/80 hover:bg-white/10"><LogOut size={17}/> Sign out</button><div className="px-3 pt-2 text-[10px] text-blue-100/40">Digital Court Case Tracking · v1.0</div></div>
    </aside>
  </>;
}
