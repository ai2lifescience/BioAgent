import { useLayoutEffect, useRef, useState } from 'react';
import type { FormEvent, KeyboardEvent, RefObject } from 'react';
import type { ModelOption } from '../../types';
import { LineIcon } from '../../components/icons';

export interface AttachedChip { path: string; name: string }

export interface ComposerProps {
  models: ModelOption[];
  prompt: string;
  onPromptChange: (value: string) => void;
  fileCount?: number;
  attachedFiles?: AttachedChip[];
  onRemoveFile?: (path: string) => void | Promise<void>;
  running?: boolean;
  disabled?: boolean;
  model: string;
  turns: number;
  onModelChange: (value: string) => void;
  onTurnsChange: (value: number) => void;
  onSubmit: () => void | Promise<void>;
  sendId?: string;
  onStop?: () => void | Promise<void>;
  stopping?: boolean;
  stopDisabled?: boolean;
  onAttach?: () => void;
  textareaRef?: RefObject<HTMLTextAreaElement | null>;
}

function Icon({ name, size = 18 }: { name: 'clip' | 'arrow' | 'close'; size?: number }) {
  return <LineIcon name={name} size={size} />;
}

function modelLabel(option: ModelOption) { return `${option.label || option.key}${option.cost_tier ? ` (${option.cost_tier})` : ''}`; }

export function Composer({
  models, prompt, onPromptChange, fileCount = 0, attachedFiles = [], onRemoveFile, running = false, disabled = false, model, turns,
  onModelChange, onTurnsChange, onSubmit, onStop, onAttach, textareaRef, sendId, stopping = false, stopDisabled = false,
}: ComposerProps) {
  const localRef = useRef<HTMLTextAreaElement>(null);
  const ref = textareaRef || localRef;
  const [composing, setComposing] = useState(false);
  const locked = disabled || running;
  useLayoutEffect(() => {
    const element = ref.current; if (!element) return;
    element.style.height = 'auto';
    element.style.height = `${Math.min(Math.max(element.scrollHeight, 76), 240)}px`;
  }, [prompt, ref]);
  const submit = (event?: FormEvent) => { event?.preventDefault(); if (!locked && prompt.trim()) void onSubmit(); };
  const keyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key !== 'Enter' || event.shiftKey || composing || event.nativeEvent.isComposing || locked) return;
    event.preventDefault(); submit();
  };
  return <form className="composer" onSubmit={submit} aria-busy={running}>
    {attachedFiles.length > 0 && <div className="composer-chips" aria-label="Attached files">
      {attachedFiles.map(file => <span className="composer-chip" key={file.path} title={file.path}>
        <Icon name="clip" size={12} />
        <span>{file.name}</span>
        {onRemoveFile && !locked && <button type="button" onClick={() => void onRemoveFile(file.path)} aria-label={`Remove ${file.name}`}><Icon name="close" size={11} /></button>}
      </span>)}
    </div>}
    <textarea ref={ref} value={prompt} rows={2} disabled={disabled} placeholder="Ask Pipeline2Agent… (attach data when needed)" aria-label="Message Pipeline2Agent" onChange={event => onPromptChange(event.target.value)} onKeyDown={keyDown} onCompositionStart={() => setComposing(true)} onCompositionEnd={() => setComposing(false)} />
    <div className="composer-toolbar"><div className="composer-left"><div className="composer-attach"><button className="attach-button" type="button" disabled={locked} onClick={onAttach} aria-label="Attach files"><Icon name="clip" /></button><span className="file-hint">{fileCount ? `${fileCount} file${fileCount === 1 ? '' : 's'} attached` : 'Add files'}</span></div><div className="settings"><label>Model<select value={model} disabled={locked} onChange={event => onModelChange(event.target.value)} aria-label="Model">{models.map(option => <option value={option.key} key={option.key}>{modelLabel(option)}</option>)}</select></label><label className="turns">Turns<input type="number" min={1} max={100} value={turns} disabled={locked} onChange={event => onTurnsChange(Math.max(1, Math.min(100, Number(event.target.value) || 1)))} aria-label="Maximum turns" /></label></div></div><div className="composer-right"><span className="shortcut">Enter to send · Shift + Enter for a new line</span>{running && !onStop ? <span className="run-notice" role="status">Running…</span> : running ? <button id={sendId} className="send-button stop" type="button" disabled={stopping || stopDisabled} onClick={() => void onStop?.()} aria-label={stopping ? "Stopping current request" : "Stop current request"} title={stopping ? "Waiting for cancellation" : "Stop this request and its pipelines"}><span className="stop-glyph" /></button> : <button id={sendId} className="send-button" type="submit" disabled={locked} aria-label="Send message"><Icon name="arrow" /></button>}</div></div>
  </form>;
}

export { Composer as ChatComposer };
