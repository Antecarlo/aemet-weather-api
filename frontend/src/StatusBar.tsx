import type { Status } from "./consoleState";

type Props = {
  status: Status;
  busy: boolean;
  onAction: () => void;
};

export function StatusBar({ status, busy, onAction }: Props) {
  return (
    <div className="status-bar">
      <div role="status" className={`status tone-${status.tone}`}>
        {status.message}
      </div>
      <button
        type="button"
        className={status.emphasised ? "action emphasised" : "action"}
        disabled={!status.enabled}
        aria-busy={busy}
        onClick={onAction}
      >
        {status.action}
      </button>
    </div>
  );
}
