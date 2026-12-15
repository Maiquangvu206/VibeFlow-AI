import { useState } from "react";
import type { Control } from "./security";

const labels:Record<string,string[]> = {
  document:["Tệp không hợp lệ. Kiểm tra tên, định dạng và giới hạn 1 MiB.","Invalid file. Check the name, format and 1 MiB limit.","ファイル名、形式、1 MiB の上限を確認してください。"],
  open:["Mở dự án","Open projects","プロジェクトを開く"],
  create:["Tạo dự án","Create project","新規作成"],
  name:["Tên dự án","Project name","プロジェクト名"],
  message:["Gửi tin nhắn","Send message","送信"],
  upload:["Tài liệu","Document","資料"],
  proposal:["Đề xuất baseline","Propose baseline","基準案"],
  change:["Yêu cầu thay đổi","Request change","変更依頼"],
  impact:["Ảnh hưởng dự kiến","Expected impact","影響範囲"],
  approve:["Phê duyệt","Approve","承認"],
  reject:["Từ chối","Reject","却下"],
  content:["Tin nhắn hoặc toàn bộ yêu cầu đề xuất","Message or full proposed requirements","メッセージまたは要件全文"],
  error:["Không thể lưu. Kiểm tra dữ liệu và mở lại dự án.","Unable to save. Check the input and reopen the project.","入力を確認し、再度開いてください。"],
  init:["Hãy khởi tạo trong Quản trị trước.","Initialize in Admin first.","先に管理画面で初期化してください。"],
  note:["AI đang tắt. Chỉ dùng dữ liệu thử.","AI is off. Test data only.","AI は無効です。テストデータ専用。"]
};
type Entry={id:string;op:string;text:string;created:string;impact?:string;revision:number;hash?:string};
type View={projects:Record<string,string>;project?:string;events?:Entry[]};

export function Portal({control,lang}:{control:Control;lang:string}){
  const t=(k:string)=>labels[k]?.[lang==="vi"?0:lang==="ja"?2:1]??k;
  const [view,setView]=useState<View>({projects:{}});
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [name,setName]=useState("");
  const [text,setText]=useState("");
  const [impact,setImpact]=useState("");
  const events=view.events??[];
  const revision=events.filter(e=>e.op==="approve").length;
  const last=events.filter(e=>["proposal","change","approve","reject"].includes(e.op)).at(-1);
  const pending=last && ["proposal","change"].includes(last.op)?last:undefined;
  async function send(op:string,project=view.project,file?:File){
    setBusy(true);
    setError("");
    try{
      if(op==="list" && !JSON.parse(await control("status")).project){setError("init");return;}
      let data="";
      if(file){
        if(!file.size || file.size>1048576){setError("document");return;}
        const bytes=new Uint8Array(await file.arrayBuffer());
        for(let i=0;i<bytes.length;i+=8192)data+=String.fromCharCode(...bytes.subarray(i,i+8192));
      }
      const payload={op,project:op==="create"?undefined:project,
        text:file?.name??(op==="create"?name:["message","proposal","change"].includes(op)?text:""),
        impact:op==="change"?impact:"",target:pending?.hash??String(revision),data:btoa(data)};
      const next=JSON.parse(await control(`portal ${JSON.stringify(payload)}`));
      if(next.error==="document"){setError("document");return;}
      if(!next.projects)throw Error();
      setView(next);
      setText("");setImpact("");setName("");
    }catch{setError("error");}finally{setBusy(false);}
  }
  return <fieldset className="portal" disabled={busy}>
    <legend>{t("note")}</legend>
    <button type="button" onClick={()=>send("list")}>{t("open")}</button>
    <input aria-label={t("name")} placeholder={t("name")} maxLength={100} value={name} onChange={e=>setName(e.target.value)}/>
    <button type="button" disabled={!name.trim()} onClick={()=>send("create")}>{t("create")}</button>
    <div>{Object.entries(view.projects).map(([id,title])=><button type="button" key={id} aria-pressed={view.project===id} onClick={()=>send("read",id)}>{title}</button>)}</div>
    {view.project && <>
      <h2>{view.projects[view.project]} · v{revision}</h2>
      <ol>{events.map(e=><li key={e.id}><strong>{t(e.op)} · v{e.revision}</strong> <time>{new Date(e.created).toLocaleString(lang)}</time>
        <div>{e.text}</div>{e.impact && <div>{t("impact")} — {e.impact}</div>}</li>)}</ol>
      {pending && <section><div>{pending.text}<p>{pending.impact}</p><code>{pending.hash}</code></div>
        <button type="button" onClick={()=>send("approve")}>{t("approve")}</button>
        <button type="button" onClick={()=>send("reject")}>{t("reject")}</button></section>}
      <textarea aria-label={t("content")} placeholder={t("content")} maxLength={4000} value={text} onChange={e=>setText(e.target.value)}/>
      <button type="button" disabled={!text.trim()} onClick={()=>send("message")}>{t("message")}</button>
      <label>{t("upload")} · PDF, DOCX, TXT, MD ≤ 1 MiB <input type="file" accept=".pdf,.docx,.txt,.md" onChange={e=>{const f=e.target.files?.[0];if(f)void send("upload",view.project,f);e.target.value="";}}/></label>
      {!pending && <>{revision>0 && <input aria-label={t("impact")} placeholder={t("impact")} value={impact} maxLength={2000} onChange={e=>setImpact(e.target.value)}/>}
        <button type="button" disabled={!text.trim() || (revision>0&&!impact.trim())} onClick={()=>send(revision?"change":"proposal")}>{t(revision?"change":"proposal")}</button></>}
    </>}
    {error && <p role="alert">{t(error)}</p>}
  </fieldset>;
}
