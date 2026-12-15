'use client';

import { useCallback, useEffect, useState } from 'react';
import { applicationsService, type Application } from '@/lib/api/services/applications';
import { ApiError } from '@/lib/api/client';
import { Button, Card, Chip, EmptyState, Input, Spinner, Table, Textarea } from '@/components/ui';
import { PageHeader } from '@/components/features';

const filters = ['pending', 'approved', 'rejected', 'all'];

export default function AccountApprovalsPage() {
  const [filter, setFilter] = useState('pending');
  const [rows, setRows] = useState<Application[]>([]);
  const [selected, setSelected] = useState<Application | null>(null);
  const [search, setSearch] = useState('');
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [pendingCount, setPendingCount] = useState(0);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try { const response = await applicationsService.list(filter, search, page); setRows(response.results); setTotal(response.count); setPendingCount(response.pending_count); }
    catch (err) { setError(err instanceof Error ? err.message : 'Unable to load applications.'); }
    finally { setLoading(false); }
  }, [filter, search, page]);
  useEffect(() => { void load(); }, [load]);

  async function review(action:'approve'|'reject') {
    if (!selected || !window.confirm(`${action === 'approve' ? 'Approve' : 'Reject'} ${selected.full_name}'s account application?`)) return;
    setBusy(true); setError(''); setNotice('');
    try {
      if (action === 'approve') await applicationsService.approve(selected.id);
      else await applicationsService.reject(selected.id, reason);
      setNotice(`Application ${action === 'approve' ? 'approved' : 'rejected'}.`); setSelected(null); setReason(''); await load();
    } catch (err) { setError(err instanceof ApiError && err.status === 409 ? 'This application has already been reviewed. Refresh the list to see its current status.' : err instanceof Error ? err.message : 'Unable to review application.'); }
    finally { setBusy(false); }
  }

  return <><PageHeader title="Account approvals" description={`${pendingCount} applications awaiting review`} />
    <Card className="mb-5"><div className="flex flex-wrap items-center gap-3">{filters.map((item) => <Button key={item} variant={filter === item ? 'primary' : 'secondary'} onClick={() => setFilter(item)} className="capitalize">{item}</Button>)}<Input className="ml-auto max-w-xs" placeholder="Search name or email" value={search} onChange={(event) => setSearch(event.target.value)} onKeyDown={(event) => { if(event.key==='Enter') void load(); }} /></div></Card>
    {error && <Card className="mb-4"><p role="alert" className="text-sm text-red-700">{error}</p><Button className="mt-3" variant="secondary" onClick={() => void load()}>Retry</Button></Card>}
    {notice && <p role="status" className="mb-4 text-sm text-green-800">{notice}</p>}
    {loading ? <Card><Spinner/></Card> : rows.length ? <Card className="!p-0"><Table headers={['Full name','Email','Phone','Requested role','Submitted','Status','']}>
      {rows.map((application) => <tr key={application.id} className="border-b border-border"><td className="px-4 py-3">{application.full_name}</td><td className="px-4 py-3">{application.email}</td><td className="px-4 py-3">{application.phone}</td><td className="px-4 py-3 capitalize">{application.requested_role}</td><td className="px-4 py-3">{new Date(application.submitted_at).toLocaleDateString()}</td><td className="px-4 py-3"><Chip>{application.approval_status}</Chip></td><td className="px-4 py-3"><Button variant="secondary" onClick={() => setSelected(application)}>View</Button></td></tr>)}
    </Table></Card> : <Card><EmptyState title="No applications" detail="There are no applications in this view."/></Card>}
    {!loading && total > 20 && <div className="mt-4 flex items-center justify-between text-sm text-muted"><span>Showing {(page-1)*20+1}–{Math.min(page*20,total)} of {total} applications</span><div className="flex gap-2"><Button variant="secondary" disabled={page<=1} onClick={()=>setPage(page-1)}>Previous</Button><Button variant="secondary" disabled={page*20>=total} onClick={()=>setPage(page+1)}>Next</Button></div></div>}
    {selected && <div className="fixed inset-0 z-50 grid place-items-center bg-slate-950/40 p-4"><Card className="w-full max-w-xl space-y-4"><div className="flex items-start justify-between"><div><h2 className="text-lg font-bold">{selected.full_name}</h2><p className="text-sm text-muted">Account application</p></div><Button variant="ghost" onClick={() => setSelected(null)}>Close</Button></div>
      <dl className="grid gap-3 text-sm sm:grid-cols-2"><div><dt className="text-muted">Email</dt><dd>{selected.email}</dd></div><div><dt className="text-muted">Phone</dt><dd>{selected.phone}</dd></div><div><dt className="text-muted">Requested role</dt><dd className="capitalize">{selected.requested_role}</dd></div><div><dt className="text-muted">Submitted</dt><dd>{new Date(selected.submitted_at).toLocaleString()}</dd></div><div><dt className="text-muted">Status</dt><dd className="capitalize">{selected.approval_status}</dd></div>{selected.reviewed_by && <div><dt className="text-muted">Reviewed by</dt><dd>{selected.reviewed_by}</dd></div>}{selected.reviewed_at && <div><dt className="text-muted">Reviewed at</dt><dd>{new Date(selected.reviewed_at).toLocaleString()}</dd></div>}{selected.rejection_reason && <div className="sm:col-span-2"><dt className="text-muted">Rejection reason</dt><dd>{selected.rejection_reason}</dd></div>}</dl>
      {selected.approval_status === 'pending' && <><label className="grid gap-1 text-sm font-semibold">Rejection reason (optional)<Textarea maxLength={500} value={reason} onChange={(event) => setReason(event.target.value)} /></label><div className="flex justify-end gap-3"><Button variant="secondary" disabled={busy} onClick={() => void review('reject')}>Reject</Button><Button disabled={busy} onClick={() => void review('approve')}>{busy ? 'Saving…' : 'Approve'}</Button></div></>}
    </Card></div>}
  </>;
}
