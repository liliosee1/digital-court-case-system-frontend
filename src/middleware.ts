import { NextRequest, NextResponse } from 'next/server';
import type { Role } from './types';
import { ROLE_HOME } from './lib/nav';

const roles:Role[] = ['administrator','registrar','judge','advocate','litigant'];
const allowed:Record<string,Role[]> = {
  '/dashboard':['administrator','registrar'], '/cases':['administrator','registrar','judge','advocate'],
  '/hearings':['administrator','registrar'], '/parties':['registrar'], '/hearing-schedule':['registrar','judge'],
  '/judgment':['judge'], '/my-cases':['judge'], '/authorised-cases':['advocate'], '/hearing-dates':['advocate'],
  '/users':['administrator'], '/courtrooms':['administrator'], '/reports':['administrator'], '/account-approvals':['administrator'],
};

export function middleware(req:NextRequest) {
  const { pathname } = req.nextUrl;
  const cookie = req.cookies.get('dccs_role')?.value;
  const role = roles.includes(cookie as Role) ? cookie as Role : undefined;
  if ((pathname === '/login' || pathname === '/register') && role) return NextResponse.redirect(new URL(ROLE_HOME[role], req.url));
  if (pathname === '/login' || pathname === '/register' || pathname === '/track' || pathname === '/reset-password') return NextResponse.next();
  if (!role) return NextResponse.redirect(new URL('/login', req.url));
  const base = `/${pathname.split('/')[1] || ''}`;
  let permitted = allowed[base];
  if (pathname === '/cases/new' || /^\/cases\/\d+\/edit$/.test(pathname)) permitted = ['administrator','registrar'];
  if (/^\/cases\/\d+$/.test(pathname)) permitted = ['administrator','registrar','judge','advocate'];
  if (/^\/cases\/\d+\/(assign-judge|status)$/.test(pathname)) permitted = ['administrator','registrar'];
  if (permitted && !permitted.includes(role)) return NextResponse.redirect(new URL(ROLE_HOME[role], req.url));
  return NextResponse.next();
}

export const config = { matcher:['/((?!_next/static|_next/image|favicon.ico).*)'] };
