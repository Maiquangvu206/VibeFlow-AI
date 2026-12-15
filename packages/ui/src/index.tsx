import { createInstance } from "i18next";
import { useEffect, useState } from "react";
import { type Control, SecurityCenter } from "./security";
import { Portal } from "./portal";

const resources = {
  vi: { translation: { client:"Khách hàng", admin:"Quản trị", language:"Ngôn ngữ", checking:"Đang kiểm tra", online:"Sẵn sàng", offline:"Không kết nối được", retry:"Kiểm tra lại", service:"Dịch vụ cục bộ", projects:"Chưa có dự án", mode:"AI và thực thi lệnh đang tắt" } },
  en: { translation: { client:"Client", admin:"Admin", language:"Language", checking:"Checking", online:"Ready", offline:"Unavailable", retry:"Check again", service:"Local service", projects:"No projects yet", mode:"AI and command execution are disabled" } },
  ja: { translation: { client:"クライアント", admin:"管理", language:"言語", checking:"確認中", online:"準備完了", offline:"接続できません", retry:"再確認", service:"ローカルサービス", projects:"プロジェクトはまだありません", mode:"AI とコマンド実行は無効です" } }
};
const i18n = createInstance();
void i18n.init({ resources, fallbackLng:"vi", initAsync:false });

export function Shell({probe, control}: {probe: (signal: AbortSignal) => Promise<boolean>; control?: Control}) {
  const [lang,setLang] = useState(() => navigator.languages.map(code=>code.split("-")[0]).find(code=>Object.hasOwn(resources,code)) || "vi");
  const [page,setPage] = useState("client");
  const [state,setState] = useState("checking");

  const t = i18n.getFixedT(lang);

  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  useEffect(() => {
    if (state !== "checking") return;
    const request = new AbortController();
    const timer = setTimeout(() => {
      request.abort();
      setState("offline");
    }, 3000);
    void probe(request.signal).catch(() => false).then(ok => {
      clearTimeout(timer);
      if (!request.signal.aborted) setState(ok ? "online" : "offline");
    });
    return () => { clearTimeout(timer); request.abort(); };
  }, [probe,state]);

  return <main>
    <header><strong>VibeFlow AI</strong>
      <select aria-label={t("language")} value={lang} onChange={e=>setLang(e.target.value)}>
        <option value="vi">Tiếng Việt</option><option value="en">English</option><option value="ja">日本語</option>
      </select>
    </header>
    <nav>{["client","admin"].map(key=><button type="button" key={key} aria-pressed={page===key} onClick={()=>setPage(key)}>{t(key)}</button>)}</nav>
    <h1>{t(page)}</h1>
    {page==="client" && control ? <Portal lang={lang} control={control}/> : <p>{t(page==="client"?"projects":"mode")}</p>}
    <section>
      <div><strong>{t("service")}</strong><div aria-live="polite" data-state={state}>{t(state)}</div></div>
      <button type="button" disabled={state==="checking"} onClick={()=>{ setState("checking"); }}>{t("retry")}</button>
    </section>
    {page==="admin" && <SecurityCenter lang={lang} control={control} />}
  </main>;
}
