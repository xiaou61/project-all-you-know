const STATUS_LABELS: Record<string, string> = {
  completed: "已完成",
  failed: "失败",
  pending: "等待中",
  queued: "排队中",
  ready: "已就绪",
  running: "分析中",
  skipped: "已跳过"
};

export function StatusPill({ status }: { status: string }) {
  return <span className={`status-pill status-${status}`}>{STATUS_LABELS[status] ?? status}</span>;
}

