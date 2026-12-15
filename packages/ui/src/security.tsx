import { useCallback, useEffect, useState } from "react";

const pages = ["overview","sandbox","permissions","pending","events","audit","vault","limits","recovery","emergency"] as const;
type Page = typeof pages[number];
type Operation = "status" | "initialize" | "backup" | "checkpoint" | "restore" | "pause" | "stop" | "resume" | "revoke";
export type Control = (operation: Operation | `portal ${string}`) => Promise<string>;

const labels: Record<string, [string,string,string]> = {
  title:["Trung tâm bảo mật","Security center","セキュリティセンター"],
  overview:["Tổng quan","Overview","概要"],
  sandbox:["Môi trường cách ly","Sandbox status","サンドボックス"],
  permissions:["Quyền dự án","Project permissions","プロジェクト権限"],
  pending:["Chờ phê duyệt","Pending approvals","承認待ち"],
  events:["Sự kiện bảo mật","Security events","セキュリティイベント"],
  audit:["Nhật ký kiểm toán","Audit logs","監査ログ"],
  vault:["Kho xác thực","Credentials","認証情報"],
  limits:["Giới hạn tài nguyên","Resource limits","リソース制限"],
  recovery:["Sao lưu và khôi phục","Backup and recovery","バックアップと復元"],
  emergency:["Dừng khẩn cấp","Emergency stop","緊急停止"],
  status:["Làm mới","Refresh","更新"],
  stop:["Dừng mọi tác vụ","Stop all tasks","全タスクを停止"],
  stopped:["Đã dừng khẩn cấp","Emergency stop active","緊急停止中"],
  paused:["Dự án đã tạm dừng","Project paused","一時停止中"],
  pause:["Tạm dừng dự án","Pause project","プロジェクトを一時停止"],
  resume:["Cho phép tác vụ mới","Allow new tasks","新規タスクを許可"],
  resumePrompt:["Bỏ dừng toàn hệ thống và mở lại dự án này? Tác vụ cũ sẽ không chạy lại.","Clear the global stop and resume this project? Previous tasks will not restart.","全体の停止を解除してこのプロジェクトを再開しますか？既存のタスクは再実行されません。"],
  revoke:["Thu hồi phiên","Revoke session","セッションを無効化"],
  initialize:["Khởi tạo vùng dự án riêng","Initialize private project","個別プロジェクトを初期化"],
  missing:["Chưa có dự án","No project","プロジェクトなし"],
  unavailable:["Không có phiên quản trị. Mở desktop với --managed.","No admin session. Open desktop with --managed.","管理セッションがありません。--managed で起動してください。"],
  blocked:["Đã chặn thực thi. OCI và VM chưa được xác minh.","Execution blocked. OCI and VM are unverified.","実行をブロック中。OCI と VM は未検証です。"],
  available:["Đã phát hiện kho hệ điều hành","OS credential backend detected","OS の認証ストアを検出"],
  locked:["Không truy cập được kho. Từ chối lưu.","Store unavailable. Saving denied.","利用不可。保存は拒否されます。"],
  empty:["Không có bản ghi","No records","記録なし"],
  valid:["Chuỗi băm khớp","Hash chain verified","ハッシュチェーン一致"],
  invalid:["Chuỗi băm không khớp","Hash chain mismatch","ハッシュチェーン不一致"],
  backup:["Sao lưu dữ liệu và tệp dự án","Back up database and project files","DB とプロジェクトファイルをバックアップ"],
  checkpoint:["Tạo checkpoint","Create checkpoint","チェックポイント作成"],
  restore:["Khôi phục bản sao mới","Restore to new folder","新規フォルダーに復元"],
  checkpoints:["Số checkpoint","Checkpoints","チェックポイント数"],
  confirm:["Xác nhận thao tác này?","Confirm this action?","この操作を実行しますか？"],
  done:["Đã thực hiện","Completed","完了"],
  error:["Thao tác thất bại hoặc phiên hết hạn","Operation failed or session expired","操作失敗またはセッション期限切れ"],
  checking:["Đang kiểm tra","Checking","確認中"],
  usage:["Mẫu toàn máy","Host sample","ホストの測定値"],
  cpu_percent:["CPU (%)","CPU (%)","CPU (%)"],
  available_mib:["RAM khả dụng (MiB)","Available RAM (MiB)","空き RAM (MiB)"],
  free_mib:["Đĩa trống (MiB)","Free disk (MiB)","空きディスク (MiB)"],
  processes:["Tiến trình","Processes","プロセス"],
  uptime_seconds:["Thời gian backend (s)","Backend uptime (s)","バックエンド稼働時間 (秒)"],
  running:["Tác vụ đang chạy","Running tasks","実行中タスク"],
  slots:["Tác vụ đồng thời","Concurrent tasks","同時タスク"],
  seconds:["Thời hạn (s)","Timeout (s)","制限時間 (秒)"],
  ram_mib:["RAM (MiB)","RAM (MiB)","RAM (MiB)"],
  disk_mib:["Đĩa (MiB)","Disk (MiB)","ディスク (MiB)"],
  pids:["Giới hạn PID","PID limit","PID 上限"],
  read:["Đọc file","Read files","読み込み"],write:["Ghi file","Write files","書き込み"],
  execute:["Chạy lệnh","Execute commands","コマンド実行"],install:["Cài thư viện","Install dependencies","依存関係の追加"],
  network:["Kết nối mạng","Network","ネットワーク"],secret:["Đọc bí mật","Access secrets","秘密情報の取得"],
  commit:["Git commit","Git commit","Git コミット"],push:["Git push","Git push","Git プッシュ"],
  delete:["Xóa dữ liệu","Delete data","削除"],deploy:["Triển khai","Deploy","デプロイ"],
  admin:["Quản trị","Admin","管理"],DENY:["Từ chối","Deny","拒否"],ALLOW:["Cho phép","Allow","許可"],
  REQUIRE_APPROVAL:["Cần duyệt","Approval required","要承認"],
  note:["Dừng được lưu sau khi thoát. Không tự khởi động lại.","Stop persists across restarts. No automatic resume.","停止状態は再起動後も維持されます。"],
  last:["Tối đa 50 bản ghi gần nhất","Up to 50 recent entries","直近の最大50件"],
};

type EventRow = {id:string; created:string; action:string; result:string; error:string|null};
type Snapshot = {
  sandbox:string; stopped:boolean; vault:boolean; usage:Record<string,number>;
  project:string|null; policy:string; permissions:Record<string,string>; paused:boolean;
  pending:{id:string;action:string;actor:string;expires:number}[];
  events:EventRow[]; integrity:boolean; limits:Record<string,number>; running:number; checkpoints:number;
};

export function SecurityCenter({lang,control}:{lang:string;control?:Control}) {
  const t = (key:string) => labels[key]?.[lang==="en"?1:lang==="ja"?2:0] ?? key;
  const [page,select] = useState<Page>("overview");
  const [data,setData] = useState<Snapshot>();
  const [message,setMessage] = useState("checking");
  const [busy,setBusy] = useState(false);
  const run = useCallback(async (op:Operation) => {
    if (!control) {setMessage("unavailable"); return;}
    setBusy(true);
    try {
      const reply = JSON.parse(await control(op));
      if (reply.revoked) {setData(undefined);setMessage("unavailable");return;}
      if (reply.error || typeof reply.stopped!=="boolean" || reply.sandbox!=="blocked" ||
          typeof reply.vault!=="boolean" || !reply.usage ||
          (reply.project!==null && (!reply.events || !reply.limits || !reply.pending || !reply.permissions))) {
        throw new Error();
      }
      setData(reply);
      setMessage(op==="status"?"":"done");
    } catch {setData(undefined);setMessage("error");}
    finally {setBusy(false);}
  },[control]);
  useEffect(()=>{void run("status");},[run]);
  function button(op:Operation) {
    return <button type="button" disabled={busy} data-op={op} onClick={()=>{
      if (op==="status" || op==="stop" || window.confirm(t(op==="resume"?"resumePrompt":"confirm"))) void run(op);
    }}>{t(op)}</button>;
  }
  function facts(values: Record<string,string|number>) {
    return <dl>{Object.entries(values).map(([key,value])=><div key={key}><dt>{t(key)}</dt><dd>{typeof value==="number"?value:t(value)}</dd></div>)}</dl>;
  }
  function panel(s:Snapshot) {
    if (page==="vault") return t(s.vault?"available":"locked");
    if (page==="sandbox") return t(s.sandbox);
    if (page==="emergency") return <><p>{t("note")}</p>{s.stopped?t("stopped"):button("stop")}</>;
    if (page==="overview") return <>
      <p>{t(s.sandbox)}</p>
      {s.project?facts({running:s.running}):button("initialize")}
      <h4>{t("usage")}</h4>{facts(s.usage)}
      {s.project && button(s.paused || s.stopped?"resume":"pause")} {button("revoke")}
    </>;
    if (!s.project) return t("missing");
    if (page==="limits") return facts(s.limits);
    if (page==="permissions") return <><code>{s.policy}</code>{facts(s.permissions)}</>;
    if (page==="pending") return s.pending.length?s.pending.map(row=><p key={row.id}>{t(row.action)} · {row.actor} · {new Date(row.expires*1000).toLocaleString(lang)}</p>):t("empty");
    if (page==="recovery") return <>{facts({checkpoints:s.checkpoints})}{button("backup")} {button("checkpoint")} {s.checkpoints>0 && button("restore")}</>;
    const rows = s.events.filter(r=>page==="audit" || r.error || r.result==="stop" || r.result==="pause");
    return <>
      <p>{t(s.integrity?"valid":"invalid")} · {t("last")}</p>
      {rows.length?rows.map(r=><p key={r.id}><time>{new Date(r.created).toLocaleString(lang)}</time> · {t(r.action)} · {t(r.result)} {r.error}<br/><code>{r.id}</code></p>):t("empty")}
    </>;
  }
  return <article className="security">
    <header><h2>{t("title")}</h2>{control && button("status")}</header>
    {data && <header><code>{data.project??t("missing")}</code>{data.stopped?t("stopped"):button("stop")}</header>}
    {data?.paused && <p>{t("paused")}</p>}
    <div className="panels">
      <aside>{pages.map(id=><button type="button" key={id} aria-pressed={page===id} onClick={()=>select(id)}>{t(id)}</button>)}</aside>
      <div><h3>{t(page)}</h3><p aria-live="polite">{t(message)}</p>{data && panel(data)}</div>
    </div>
  </article>;
}
