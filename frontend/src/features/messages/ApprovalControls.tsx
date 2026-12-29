import { useEffect, useRef, useState } from 'react';
import type { Approval, RunResult, StreamFrame } from '../../types';
import { createApiClient } from '../../api';
import { ApprovalCompactSummary, ApprovalPreview, describeApproval } from './ApprovalPreview';
import type { LiveStepState } from './ApprovalPreview';

export interface ApprovalMeta { approved?: boolean; intermediate?: boolean; item?: Approval }
interface Props { result: RunResult; busy: boolean; onResult: (result: RunResult, meta?: ApprovalMeta) => void; onBusy: (busy: boolean) => void; onProgress?: (frame: StreamFrame) => void }

export default function ApprovalControls({ result, busy, onResult, onBusy, onProgress }: Props) {
  const [status, setStatus] = useState<Record<string, string>>({});
  const api = createApiClient(undefined, undefined, 'poll');
  const controllerRef = useRef<AbortController | null>(null);
  useEffect(() => () => controllerRef.current?.abort(), []);
  const [expandedMap, setExpandedMap] = useState<Record<string, boolean>>({});
  const [decidedMap, setDecidedMap] = useState<Record<string, 'approved' | 'rejected'>>({});
  const [stepStates, setStepStates] = useState<Record<string, Record<string, LiveStepState>>>({});
  const stepStartedRef = useRef<Record<string, number>>({});

  if (!Array.isArray(result.approvals) || !result.approvals.length) return null;

  const decide = async (item: Approval, approved: boolean) => {
    if (busy || !result.approval_required || item.approved !== undefined || status[item.approval_id]) return;
    const key = item.approval_id;
    onBusy(true);
    setDecidedMap(prev => ({ ...prev, [key]: approved ? 'approved' : 'rejected' }));
    setStatus(prev => ({ ...prev, [key]: approved ? 'Approval submitted. Execution is in progress…' : 'Rejection submitted. Finishing the request…' }));
    setExpandedMap(prev => ({ ...prev, [key]: false }));
    const controller = new AbortController();
    controllerRef.current = controller;
    try {
      const next = await api.approve({ session_id: result.session_id, approval_id: key, approved }, controller.signal, frame => {
        onProgress?.(frame);
        if (frame.event === 'pipeline_job_status') {
          const state = String(frame.payload.status || 'running');
          if (frame.payload.workflow_id && frame.payload.step_id) {
            const sid = String(frame.payload.step_id);
            const timerKey = `${key}:${sid}`;
            if (['running', 'queued'].includes(state) && !stepStartedRef.current[timerKey]) {
              stepStartedRef.current[timerKey] = Date.now();
            }
            const elapsedSeconds =
              ['succeeded', 'failed', 'cancelled'].includes(state) && stepStartedRef.current[timerKey]
                ? (Date.now() - stepStartedRef.current[timerKey]) / 1000
                : undefined;
            setStepStates(prev => ({
              ...prev,
              [key]: {
                ...(prev[key] || {}),
                [sid]: { status: state, elapsedSeconds },
              },
            }));
          }
          const message = frame.payload.workflow_id
            ? `Workflow step ${String(frame.payload.step_id)} · ${state}`
            : ['queued', 'running'].includes(state)
              ? `Pipeline ${state}. Waiting for verified results…`
              : `Pipeline ${state}. Preparing the result summary…`;
          setStatus(prev => ({ ...prev, [key]: message }));
        } else if (frame.event === 'status') setStatus(prev => ({ ...prev, [key]: String(frame.payload.message || 'Resuming the run…') }));
      });
      const error = next.error ? String(next.error) : next.status === 'error' || next.runtime?.status === 'error' ? String(next.answer || 'Approval request failed.') : '';
      if (error) throw new Error(error);
      const decision = { approved, approval_id: key, tool_name: item.tool_name, arguments: item.arguments || null, plan: (item as Approval & { plan?: unknown }).plan || null };
      if (next.approval_required && Array.isArray(next.approvals) && next.approvals.length) {
        setStatus(prev => ({ ...prev, [key]: approved ? 'Approved. Reviewing the remaining requested operation…' : 'Rejected. Reviewing the remaining requested operation…' }));
        onResult(next, { approved, item, intermediate: true });
      } else {
        setStatus(prev => ({ ...prev, [key]: approved ? 'Approved. Execution details are shown below.' : 'Rejected. No execution was started.' }));
        onResult({ ...next, approval_decision: decision }, { approved, item });
      }
    } catch (error) {
      if (controller.signal.aborted) return;
      setStatus(prev => ({ ...prev, [key]: error instanceof Error ? error.message : String(error) }));
    } finally {
      if (!controller.signal.aborted) onBusy(false);
    }
  };

  return (
    <div className="tool-approvals">
      {result.approvals.map(item => {
        const meta = describeApproval(item);
        const decisionState: 'approved' | 'rejected' | null =
          decidedMap[item.approval_id] ?? (item.approved === true ? 'approved' : item.approved === false ? 'rejected' : null);
        const itemStatus = status[item.approval_id] || (item.approved === true ? 'Approved.' : item.approved === false ? 'Rejected.' : '');
        const isPending = Boolean(result.approval_required && !decisionState && !itemStatus);
        const disabled = busy || !isPending;
        const expanded = expandedMap[item.approval_id] ?? isPending;

        const displayTitle = decisionState
          ? meta.title.replace(/^Approve\s+/i, '')
          : meta.title;

        return (
          <section
            className={`approval-item approval-kind-${meta.kind} ${decisionState ? `is-${decisionState}` : 'is-pending'} ${meta.destructive ? 'is-destructive' : ''}`}
            key={item.approval_id}
            data-approval-id={item.approval_id}
          >
            <header className="approval-header">
              <div className="approval-heading">
                <div className="approval-title-row">
                  <span className={`approval-state-dot ${decisionState || 'pending'}`} aria-hidden="true" />
                  <strong>{displayTitle}</strong>
                  {decisionState && (
                    <span className={`approval-decision-pill is-${decisionState}`}>
                      {decisionState === 'approved' ? 'Approved' : 'Rejected'}
                    </span>
                  )}
                </div>
                {!expanded && meta.kind !== 'workflow' && meta.subtitle && <span className="approval-subtitle">{meta.subtitle}</span>}
              </div>
              <div className="approval-header-right">
                {meta.badges.length > 0 && (
                  <div className="approval-badges">
                    {meta.badges.map(badge => (
                      <span className="approval-meta-badge" key={badge}>{badge}</span>
                    ))}
                  </div>
                )}
                <button
                  type="button"
                  className="approval-expand-btn"
                  onClick={() => setExpandedMap(prev => ({ ...prev, [item.approval_id]: !expanded }))}
                >
                  {expanded ? 'Hide details' : 'Show details'}
                </button>
              </div>
            </header>

            {expanded ? (
              <ApprovalPreview item={item} stepStatuses={stepStates[item.approval_id]} />
            ) : (
              <ApprovalCompactSummary item={item} stepStatuses={stepStates[item.approval_id]} />
            )}

            {isPending && (
              <div className="approval-actions">
                <button
                  type="button"
                  className={`approval-btn-approve ${meta.destructive ? 'is-destructive' : ''}`}
                  disabled={disabled}
                  onClick={() => void decide(item, true)}
                >
                  {meta.approveLabel}
                </button>
                <button
                  type="button"
                  className="approval-btn-reject"
                  disabled={disabled}
                  onClick={() => void decide(item, false)}
                >
                  Reject
                </button>
              </div>
            )}

            {itemStatus && <p className="approval-status" role="status">{itemStatus}</p>}
          </section>
        );
      })}
    </div>
  );
}
