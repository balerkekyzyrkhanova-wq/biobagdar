import {useEffect, useState} from 'react';
import {createPortal} from 'react-dom';
import {onAuthStateChanged, signInWithEmailAndPassword, createUserWithEmailAndPassword, sendPasswordResetEmail, signOut} from 'firebase/auth';
import {collection, doc, getDoc, getDocs, query, where, orderBy, setDoc, addDoc, updateDoc, writeBatch, serverTimestamp, increment, Timestamp} from 'firebase/firestore';
import {auth, db, configured} from './firebase';
import xylem from '../content/xylem.json';
import cell from '../content/cell.json';
import animals from '../content/animals.json';
import human from '../content/human.json';
import ecokz from '../content/ecokz.json';
import photo from '../content/photo.json';
import ecofact from '../content/ecofact.json';
import success from '../content/success.json';
import redbook from '../content/redbook.json';
import nerve from '../content/nerve.json';
import reflex from '../content/reflex.json';
import sleep from '../content/sleep.json';
import chem from '../content/chem.json';
import dna from '../content/dna.json';
import micro from '../content/micro.json';
import plantresp from '../content/plantresp.json';
import plantrepro from '../content/plantrepro.json';
import animresp from '../content/animresp.json';
import animmove from '../content/animmove.json';
import {TeacherAnalytics, MyAnalysis} from './Analytics';
import {topicStats} from './analytics';
import {Ctx, Trainer, BankAttemptsList, vTitle, fmtDate} from './Olympiad';
import {TOPIC_NAMES, ALL_ITEMS, EXCLUDED, VARIANTS, STAGE_NAME, itemsOf, maxOf, meta} from './bankdata';
import {Results, badgesOf} from './Results';
import {Owl, Hero, Banner, Profile, StationMap, StationPage, TopicView, stationOf, OWL, useProfile, markSeen} from './Expedition';

const card: any = {border: '1px solid var(--bd)', borderRadius: 14, padding: 14, margin: '10px 0', background: 'var(--card)'};
const AUTH_RU: Record<string, string> = {
  'auth/invalid-credential': 'Неверная почта или пароль. Проверьте раскладку клавиатуры и заглавные буквы.',
  'auth/wrong-password': 'Неверная почта или пароль. Проверьте раскладку клавиатуры и заглавные буквы.',
  'auth/user-not-found': 'Такой почты нет. Проверьте адрес или зарегистрируйтесь заново.',
  'auth/invalid-email': 'Почта написана с ошибкой.',
  'auth/missing-password': 'Введите пароль.',
  'auth/email-already-in-use': 'На эту почту уже есть аккаунт. Нажмите «Уже есть аккаунт» и войдите.',
  'auth/weak-password': 'Пароль должен быть не короче 6 символов.',
  'auth/too-many-requests': 'Слишком много попыток. Подождите несколько минут и попробуйте снова.',
  'auth/network-request-failed': 'Нет связи с интернетом. Проверьте подключение.',
};
const msgOf = (e: any) => (e?.code === 'permission-denied' ? 'Нет доступа, либо срок или число попыток исчерпаны'
  : AUTH_RU[e?.code] || e?.message || 'Ошибка');
const mk = (arr: any[]) => arr.map(d => ({id: d.id, ...d.data()}));
// сегодняшняя дата по времени Казахстана (UTC+5), в формате 2026-12-11
const today = () => new Date(Date.now() + 5 * 3600000).toISOString().slice(0, 10);

export default function App() {
  const [u, setU] = useState<any>(null), [teacher, setT] = useState(false), [prof, setP] = useState<any>(null), [ready, setR] = useState(false);
  const load = async (x: any) => {
    setU(x);
    if (x) { setT((await getDoc(doc(db, 'teachers', x.uid))).exists()); const s = await getDoc(doc(db, 'users', x.uid)); setP(s.exists() ? s.data() : null); }
    else { setP(null); setT(false); }
    setR(true);
  };
  useEffect(() => (configured ? onAuthStateChanged(auth, load) : undefined), []);
  if (!configured) return <div className="app"><Hero/><div style={card}>Деморежим: Firebase не настроен, данные не сохраняются.</div></div>;
  if (!ready) return <div className="app">Загрузка…</div>;
  return <div className="app"><Hero onOut={u ? () => signOut(auth) : undefined}/>
    {!u ? <Auth/> : <>
      {teacher ? <Teacher uid={u.uid}/> : prof ? <Student uid={u.uid} prof={prof} reload={() => load(u)}/> : <div style={card}>Профиль не найден.</div>}</>}</div>;
}

function Auth() {
  const [em, setEm] = useState(''), [pw, setPw] = useState(''), [name, setName] = useState(''), [cls, setCls] = useState(''), [reg, setReg] = useState(false), [err, setErr] = useState(''), [ok, setOk] = useState('');
  const mail = () => em.trim().toLowerCase();
  const go = async () => {
    setErr(''); setOk('');
    try {
      if (reg) {
        if (!name.trim() || !cls.trim()) return setErr('Укажите имя, фамилию и класс');
        const c = await createUserWithEmailAndPassword(auth, mail(), pw);
        await setDoc(doc(db, 'users', c.user.uid), {name: name.trim(), cls: cls.trim()});
      } else await signInWithEmailAndPassword(auth, mail(), pw);
    } catch (e) { setErr(msgOf(e)); }
  };
  const reset = async () => {
    setErr(''); setOk('');
    if (!mail()) return setErr('Сначала впишите почту, на которую придёт письмо.');
    try { await sendPasswordResetEmail(auth, mail()); setOk('Письмо отправлено на ' + mail() + '. Откройте его и задайте новый пароль. Если письма нет — посмотрите в папке «Спам».'); }
    catch (e) { setErr(msgOf(e)); }
  };
  return <div style={card}><h2>{reg ? 'Регистрация ученика' : 'Вход'}</h2>
    {reg && <><input placeholder="Имя и фамилия" value={name} onChange={e => setName(e.target.value)}/><input placeholder="Класс" value={cls} onChange={e => setCls(e.target.value)}/></>}
    <input placeholder="Email" type="email" autoComplete="username" value={em} onChange={e => setEm(e.target.value)}/>
    <input type="password" autoComplete={reg ? 'new-password' : 'current-password'} placeholder="Пароль (от 6 символов)" value={pw} onChange={e => setPw(e.target.value)}
      onKeyDown={e => { if (e.key === 'Enter') go(); }}/>
    <div><button onClick={go}>{reg ? 'Создать учётную запись' : 'Войти'}</button> <button className="s" onClick={() => { setReg(!reg); setErr(''); setOk(''); }}>{reg ? 'Уже есть аккаунт' : 'Я новый ученик'}</button></div>
    {!reg && <button className="s xs" onClick={reset}>Забыли пароль?</button>}
    {err && <div className="warn" style={{marginTop: 8}}>{err}</div>}
    {ok && <div className="note" style={{marginTop: 8}}>{ok}</div>}
    <div className="mu" style={{marginTop: 10}}>Роль учителя выдаёт владелец проекта, самостоятельно её выбрать нельзя.</div></div>;
}

export function Nav({view, set}: any) {
  const it = [['home', '🗺️', 'Карта'], ['trainer', '🏆', 'Тренажёр'], ['results', '📊', 'Результаты'], ['diary', '📓', 'Дневник']];
  const [slot, setSlot] = useState<HTMLElement | null>(null);
  useEffect(() => { setSlot(document.getElementById('navslot')); }, []);
  const el = <nav className="nav" aria-label="Разделы">{it.map(([k, ic, t]) => <button key={k} className={view === k ? 'on' : ''} aria-current={view === k ? 'page' : undefined} onClick={() => set(k)}><b aria-hidden="true">{ic}</b>{t}</button>)}</nav>;
  return slot ? createPortal(el, slot) : el;   // на ноутбуке меню живёт в тёмной панели
}

function Student({uid, prof, reload}: any) {
  const [code, setCode] = useState(''), [as, setAs] = useState<any[]>([]), [at, setAt] = useState<any[]>([]), [w, setW] = useState<any>(null), [err, setErr] = useState(''), [view, setView] = useState('home'), [ba, setBa] = useState<any[]>([]), [bk, setBk] = useState<any>({}), [note, setNote] = useState<any>(null), [pf, setPf] = useProfile();
  const mkSet = (v: string) => (b: boolean) => { setView(b ? v : 'home'); window.scrollTo(0, 0); };
  const showD = view === 'diary', setShowD = mkSet('diary'), showT = view === 'trainer', setShowT = mkSet('trainer'), showR = view === 'results', setShowR = mkSet('results');
  const go = (v: string) => { setView(v); window.scrollTo(0, 0); };
  const shell = (x: any) => <><Nav view={showT ? 'trainer' : showR ? 'results' : showD ? 'diary' : 'home'} set={(k: string) => { setView(k); window.scrollTo(0, 0); }}/>{x}</>;
  const refresh = async () => {
    try { setBa(mk((await getDocs(query(collection(db, 'bankAttempts'), where('studentId', '==', uid)))).docs).sort((x: any, y: any) => (y.createdAt?.seconds || 0) - (x.createdAt?.seconds || 0))); } catch { setBa([]); }
    try { const k: any = {}; (await getDocs(collection(db, 'bankKeys'))).docs.forEach(d => { k[d.id] = d.data().answer; }); setBk(k); } catch {}
    try { const n = await getDoc(doc(db, 'analyses', uid)); setNote(n.exists() ? n.data() : null); } catch { setNote(null); }
    if (!prof.groupId) return;
    setAs(mk((await getDocs(query(collection(db, 'assignments'), where('groupId', '==', prof.groupId)))).docs));
    const t = await getDocs(query(collection(db, 'attempts'), where('studentId', '==', uid)));
    setAt(await Promise.all(t.docs.map(async d => ({id: d.id, ...d.data(), comments: (await getDocs(collection(db, 'attempts', d.id, 'comments'))).docs.map(c => c.data().text)}))));
  };
  useEffect(() => { refresh(); }, [prof.groupId]);
  const join = async () => {
    setErr('');
    try {
      const c = code.trim().toUpperCase(); const s = await getDoc(doc(db, 'groupCodes', c));
      if (!s.exists()) throw new Error('Группа с таким кодом не найдена');
      const gid = s.data().groupId;
      await setDoc(doc(db, 'groups', gid, 'members', uid), {code: c, joinedAt: serverTimestamp()});
      await updateDoc(doc(db, 'users', uid), {groupId: gid}); reload();
    } catch (e) { setErr(msgOf(e)); }
  };
  if (!prof.groupId) return <div style={card}><h2>Присоединиться к группе</h2><input placeholder="Код группы" value={code} onChange={e => setCode(e.target.value)}/><button onClick={join}>Войти в группу</button><div>{err}</div></div>;
  if (w) return <Work a={w} uid={uid} prof={prof} onDone={() => { setW(null); refresh(); }}/>;
  if (view.startsWith('st:')) return shell(<StationPage i={+view.slice(3)} onBack={() => go('home')} onOpen={(id: string) => go('tp:' + id)}/>);
  if (view.startsWith('tp:')) { const id = view.slice(3); markSeen(id); return shell(<><Owl text={OWL[id === 'xylem' ? 'topic' : id] || OWL.topic}/><TopicView id={id} onBack={() => go('st:' + stationOf(id))}/></>); }
  if (showR) return shell(<Results as={as} at={at} ba={ba} analysis={<MyAnalysis stats={topicStats(ba, id => bk[id], at)} note={note}/>} onBack={() => setShowR(false)}/>);
  if (showT) return shell(<Trainer uid={uid} prof={prof} onBack={() => { setShowT(false); refresh(); }}/>);
  if (showD) return shell(<Diary uid={uid} as={as} at={at} onBack={() => setShowD(false)}/>);
  const nErr = Object.values(at.reduce((m: any, t: any) => { if (Array.isArray(t.wrong) && (!m[t.assignmentId] || m[t.assignmentId].n < t.n)) m[t.assignmentId] = t; return m; }, {})).reduce((n: number, t: any) => n + t.wrong.length, 0);
  const live = as.filter((a: any) => !a.due || a.due >= today());   // просроченные задания остаются только в «Моих результатах»
  return shell(<div><Banner onGo={() => { const el = document.querySelector('.sect'); el ? el.scrollIntoView({behavior: 'smooth', block: 'start'}) : window.scrollTo(0, 400); }}/>
    <h2><span style={{fontSize: '1.6rem'}}>{pf.av}</span> <span style={{color: pf.col}}>{prof.name}</span>, {prof.cls}</h2>
    <Owl text={OWL.home}/>
    <div className="card bar"><span>🏅 Значков: {badgesOf(at).filter(b => b.ok).length} из 4</span><button onClick={() => setShowR(true)}>📊 Мои результаты</button></div>
    {live.length > 0 && <h2>Задания от учителя</h2>}
    {live.map(a => { const mine = at.filter(t => t.assignmentId === a.id).sort((x, y) => x.n - y.n); return <div key={a.id} style={card}>
      <b>Тема: {TOPIC_NAMES[a.topicId] || a.topicId}</b> · {a.mode === 'control' ? 'контрольный' : 'тренировка'} · срок: {a.due || '—'} · попыток {mine.length}/{a.tries}
      <div><button disabled={mine.length >= a.tries} onClick={() => setW(a)}>{mine.length ? 'Новая попытка' : 'Начать'}</button></div>
      {mine.map(t => <div key={t.id}>Попытка {t.n}: {t.status}{t.score != null ? ` · ${t.score}/${t.max}` : ' · результат появится после проверки учителем'}{t.comments.map((c: string, i: number) => <div key={i}>💬 {c}</div>)}</div>)}</div>; })}
    {!live.length && <div style={card}>{as.length ? 'Активных заданий нет — срок прошёл. Прошлые задания и оценки — в разделе «Мои результаты».' : 'Заданий от учителя пока нет. Ты можешь изучать готовую тему на карте.'}</div>}
    <StationMap onStation={(i: number) => go('st:' + i)} onTrainer={() => setShowT(true)}/>
    <Profile prof={pf} setProf={setPf}/>
    {nErr > 0 && <div className="warn">Вопросов для разбора в дневнике ошибок: {nErr}</div>}</div>);
}

const REASONS = ['Не знал(а) тему', 'Невнимательно прочитал(а) вопрос', 'Перепутал(а) понятия', 'Не понял(а) вопрос', 'Угадывал(а)', 'Другое'];

function Diary({uid, as, at, onBack}: any) {
  const [qs, setQs] = useState<any>({}), [dr, setDr] = useState<any>({}), [msg, setMsg] = useState(''), [loaded, setLoaded] = useState(false);
  const last: any = {};
  at.forEach((t: any) => { if (Array.isArray(t.wrong) && t.wrong.length && (!last[t.assignmentId] || last[t.assignmentId].n < t.n)) last[t.assignmentId] = t; });
  const items: any[] = [];
  Object.values(last).forEach((t: any) => { const a = as.find((x: any) => x.id === t.assignmentId); t.wrong.forEach((qid: string) => items.push({key: `${t.id}_${qid}`, t, qid, topic: a?.topicId})); });
  useEffect(() => {
    (async () => {
      const topics = Array.from(new Set(items.map(i => i.topic).filter(Boolean)));
      const m: any = {};
      for (const tp of topics) (await getDocs(query(collection(db, 'questions'), where('topicId', '==', tp), orderBy('order')))).docs.forEach(d => { m[d.id] = d.data(); });
      setQs(m);
      const d: any = {}; (await getDocs(collection(db, 'users', uid, 'diary'))).docs.forEach(x => { d[x.id] = x.data(); });
      setDr(d); setLoaded(true);
    })().catch(e => { setMsg(msgOf(e)); setLoaded(true); });
  }, []);
  const set = (k: string, patch: any) => setDr({...dr, [k]: {...dr[k], ...patch}});
  const save = async (it: any, patch: any = {}) => {
    setMsg('');
    try {
      const v = {...dr[it.key], ...patch};
      await setDoc(doc(db, 'users', uid, 'diary', it.key), {attemptId: it.t.id, qid: it.qid, topicId: it.topic || '', reason: v.reason || '', note: v.note || '', done: !!v.done, updatedAt: serverTimestamp()}, {merge: true});
      setDr({...dr, [it.key]: v}); setMsg('Сохранено');
    } catch (e) { setMsg(msgOf(e)); }
  };
  const ansText = (q: any, v: any) => v === undefined ? 'без ответа' : q.type === 'tf' ? (v ? 'Верно' : 'Неверно') : q.options?.[v];
  const left = items.filter(i => !dr[i.key]?.done).length;
  return <div><button onClick={onBack}>← Назад</button><h2>📓 Дневник ошибок</h2><Owl text={OWL.diary}/>
    <div><b>{msg}</b></div>
    {!loaded ? <div>Загрузка…</div> : !items.length ? <div style={card}>Пока нет ошибок для разбора. Дневник заполняется после того, как учитель проверит работу.</div> :
      <><div>Осталось разобрать: {left} из {items.length}</div>
      {items.sort((a, b) => (qs[a.qid]?.order ?? 0) - (qs[b.qid]?.order ?? 0)).map(it => { const q = qs[it.qid]; if (!q) return null; const d = dr[it.key] || {};
        return <div key={it.key} style={{...card, opacity: d.done ? 0.6 : 1}}>
          <div><b>{q.text}</b></div>
          <div>Мой ответ: <b>{ansText(q, it.t.answers?.[it.qid])}</b> <span style={{color: '#c2410c'}}>(не засчитан)</span></div>
          <div>Почему ошибся?
            <select value={d.reason || ''} onChange={e => set(it.key, {reason: e.target.value})}><option value="">— выберите —</option>{REASONS.map(r => <option key={r}>{r}</option>)}</select></div>
          <textarea style={{width: '100%'}} placeholder="Что нужно повторить? Как будешь запоминать? (правильный ответ уточни у учителя или в учебнике)" value={d.note || ''} onChange={e => set(it.key, {note: e.target.value})}/>
          <div><label><input type="checkbox" checked={!!d.done} onChange={e => save(it, {done: e.target.checked})}/> Разобрал(а)</label> <button onClick={() => save(it)}>Сохранить</button></div></div>; })}</>}
  </div>;
}

function Work({a, uid, prof, onDone}: any) {
  const [qs, setQs] = useState<any[]>([]), [ans, setAns] = useState<any>({}), [err, setErr] = useState(''), [busy, setBusy] = useState(false), [ok, setOk] = useState(false);
  useEffect(() => { getDocs(query(collection(db, 'questions'), where('topicId', '==', a.topicId), orderBy('order'))).then(s => setQs(mk(s.docs))); }, []);
  const send = async () => {
    setBusy(true); setErr('');
    try {
      const n = (await getDocs(query(collection(db, 'attempts'), where('assignmentId', '==', a.id), where('studentId', '==', uid)))).size + 1;
      await setDoc(doc(db, 'attempts', `${a.id}_${uid}_${n}`), {assignmentId: a.id, groupId: a.groupId, teacherId: a.teacherId, studentId: uid, studentName: `${prof.name}, ${prof.cls}`, n, answers: ans, status: 'Сдано', submittedAt: serverTimestamp()});
      setOk(true); // «отправлено» показываем только после подтверждения записи
    } catch (e) { setErr(msgOf(e)); } finally { setBusy(false); }
  };
  if (ok) return <div style={card}>Работа отправлена. Результат появится после проверки учителем.<div><button onClick={onDone}>Готово</button></div></div>;
  const skipped = qs.filter(q => ans[q.id] === undefined).length;
  return <div>{qs.map((q, i) => <div key={q.id} style={card}><b>{i + 1}.</b> {q.text}
    {(q.type === 'tf' ? ['Верно', 'Неверно'] : q.options).map((o: string, j: number) => { const v = q.type === 'tf' ? j === 0 : j;
      return <label key={j} style={{display: 'block'}}><input type="radio" name={q.id} checked={ans[q.id] === v} onChange={() => setAns({...ans, [q.id]: v})}/> {o}</label>; })}
    {q.type === 'tf' && <button onClick={() => { const n = {...ans}; delete n[q.id]; setAns(n); }}>Очистить (без ответа ≠ «Неверно»)</button>}</div>)}
    <div>Пропущено: {skipped}. Пропуск даёт 0 баллов.</div><button disabled={busy} onClick={send}>{busy ? 'Отправка…' : 'Подтвердить сдачу'}</button> <button onClick={onDone}>Назад</button><div style={{color: '#c2410c'}}>{err}</div></div>;
}

function BankAdmin() {
  const [keys, setKeys] = useState<any>({}), [sel, setSel] = useState<any>({}), [msg, setMsg] = useState(''), [open, setOpen] = useState(false);
  const [vs, setVs] = useState('district|1');
  const all = ALL_ITEMS; const [stg, vnum] = vs.split('|'); const items: any[] = itemsOf(stg as any, +vnum);
  const load = async () => { const m: any = {}; (await getDocs(query(collection(db, 'keys'), where('topicId', '==', 'bank')))).docs.forEach(d => { m[d.id] = d.data(); }); setKeys(m); };
  useEffect(() => { load().catch(e => setMsg(msgOf(e))); }, []);
  const run = async (fn: () => Promise<any>, ok: string) => { setMsg(''); try { await fn(); await load(); setMsg(ok); } catch (e) { setMsg(msgOf(e)); } };
  const seedBank = () => run(async () => {
    const b = writeBatch(db); let n = 0;
    all.forEach((q, i) => {
      const {answer, official, expl, ...pub} = q;
      if (keys[q.id]) { b.set(doc(db, 'questions', q.id), {...pub, topicId: 'bank', type: 'single', order: i}, {merge: true}); return; } // текст и порядок обновляем, подтверждение не трогаем
      n++; b.set(doc(db, 'questions', q.id), {...pub, topicId: 'bank', type: 'single', confirmed: false, order: i}); b.set(doc(db, 'keys', q.id), {answer, confirmed: false, draft: official === undefined, topicId: 'bank'});
    });
    await b.commit(); setMsg(`Новых заданий: ${n}`);
  }, 'Банк загружен: тексты и рисунки обновлены, ключи и подтверждения сохранены');
  const setConfirm = (q: any, on: boolean) => run(async () => {
    const ans = sel[q.id] ?? keys[q.id]?.answer; const b = writeBatch(db);
    b.update(doc(db, 'keys', q.id), {answer: ans, confirmed: on, draft: false}); b.update(doc(db, 'questions', q.id), {confirmed: on});
    if (on) b.set(doc(db, 'bankKeys', q.id), {answer: ans, expl: q.expl || ''}); else b.delete(doc(db, 'bankKeys', q.id));
    await b.commit();
  }, on ? 'Ключ подтверждён' : 'Подтверждение снято');
  const confirmMatched = () => run(async () => {
    const b = writeBatch(db); let n = 0;
    all.forEach(q => { const k = keys[q.id]; if (q.official === undefined || !k || k.confirmed) return; n++;
      b.update(doc(db, 'keys', q.id), {answer: q.official, confirmed: true, draft: false}); b.update(doc(db, 'questions', q.id), {confirmed: true}); b.set(doc(db, 'bankKeys', q.id), {answer: q.official, expl: q.expl || ''}); });
    if (!n) throw new Error('Нет заданий для подтверждения: загрузите задания банка или они уже подтверждены');
    await b.commit();
  }, 'Подтверждены все задания, ключи которых совпадают с загруженными файлами ответов');
  const confirmVariant = () => run(async () => {
    const b = writeBatch(db); let n = 0;
    items.forEach(q => { const k = keys[q.id]; if (!k || k.confirmed) return; const ans = sel[q.id] ?? k.answer; n++;
      b.update(doc(db, 'keys', q.id), {answer: ans, confirmed: true, draft: false}); b.update(doc(db, 'questions', q.id), {confirmed: true}); b.set(doc(db, 'bankKeys', q.id), {answer: ans, expl: q.expl || ''}); });
    if (!n) throw new Error('Нечего подтверждать: задания не загружены или уже подтверждены');
    await b.commit();
  }, 'Весь вариант подтверждён: ученики видят его в тренажёре');
  const nVar = items.filter(q => keys[q.id] && !keys[q.id].confirmed).length;
  const nMatch = all.filter(q => q.official !== undefined && keys[q.id] && !keys[q.id].confirmed).length;
  const nOk = Object.values(keys).filter((k: any) => k.confirmed).length;
  return <div style={card}><div className="bar"><div><b>🏆 Банк олимпиады</b> <span className="mu">· загружено {Object.keys(keys).length} из {all.length}, подтверждено: {nOk}</span></div>
    <button className="s xs" onClick={() => setOpen(!open)}>{open ? 'Свернуть' : 'Открыть'}</button></div>
    {msg && <div style={{position: 'sticky', top: 0, zIndex: 5, background: '#fffbe6', border: '1px solid #e5c200', borderRadius: 8, padding: 8, margin: '6px 0'}}><b>{msg}</b>{msg.startsWith('Нет доступа') && <div>Скорее всего, не загружены новые правила Firebase: в папке проекта выполните <code>npx firebase-tools deploy --only firestore --project biobagdar</code></div>}</div>}
    {open && <>
      <div style={{background: '#fff7ed', padding: 8, borderRadius: 8, margin: '8px 0'}}>Варианты 1 — образцы олимпиады «Дарын» 2025 (не авторские); ключи из загруженных вами файлов ответов. Варианты 2 и 3 составлены Claude: их ключи — <b>черновики, не официальные</b>. Проверьте каждое задание и ключ, при необходимости измените ответ и подтвердите. Ученик видит вариант в тренажёре, только когда подтверждены все его задания; подтверждённые ключи открыты ученикам для самопроверки.</div>
      <div style={{margin: '8px 0'}}><select value={vs} onChange={e => setVs(e.target.value)}>{VARIANTS.map(v => <option key={v.stage + v.variant} value={v.stage + '|' + v.variant}>{STAGE_NAME[v.stage]} · {v.title} ({itemsOf(v.stage, v.variant).length} заданий, {maxOf(itemsOf(v.stage, v.variant))} баллов)</option>)}</select></div>
      {nVar > 0 && <div style={{margin: '8px 0'}}><button onClick={() => { if (confirm(`Подтвердить ключи всех неподтверждённых заданий этого варианта (${nVar})? Делайте это только после того, как вы их проверили.`)) confirmVariant(); }}>Подтвердить весь вариант ({nVar})</button></div>}
      <button onClick={seedBank}>Загрузить задания банка ({all.length})</button>
      {nMatch > 0 && <div style={{margin: '8px 0'}}><button onClick={() => { if (confirm(`Подтвердить ${nMatch} заданий, ключи которых совпадают с загруженными вами файлами ответов (районный и областной этапы)?`)) confirmMatched(); }}>Подтвердить все совпавшие с файлом ответов ({nMatch})</button></div>}
      {items.map((q, i) => { const k = keys[q.id]; const cur = sel[q.id] ?? k?.answer;
        return <div key={q.id} style={{...card, background: k?.confirmed ? '#f0fdf4' : '#fff'}}>
          <Ctx q={q} prev={items[i - 1]}/>
          <div style={{fontSize: 13}}>{q.src}</div>
          <div style={{fontSize: 13, color: k?.confirmed ? '#15803d' : '#c2410c'}}>{!k ? 'не загружено' : k.confirmed ? 'Ключ подтверждён учителем' : (q.official !== undefined ? 'Ключ из файла ответов, ждёт вашего подтверждения' : 'Ключ требует проверки учителем (отмечен черновик)')}{q.official !== undefined && <span style={{color: '#475569'}}> · {cur === q.official ? 'совпадает с файлом ответов' : `в файле ответов: ${'ABCDE'[q.official]}`}</span>}</div>
          <b>{q.text}</b>
          {q.options.map((o: string, j: number) => <label key={j} style={{display: 'block'}}><input type="radio" name={'b_' + q.id} disabled={!k} checked={cur === j} onChange={() => setSel({...sel, [q.id]: j})}/> {o}</label>)}
          <button disabled={!k} onClick={() => setConfirm(q, true)}>Подтвердить ключ</button> {k?.confirmed && <button onClick={() => setConfirm(q, false)}>Снять подтверждение</button>}
        </div>; })}
      <h4>Не импортировано или требует проверки</h4>
      {EXCLUDED.map((e: any) => <div key={e.title} style={card}><b>{e.title}</b><div>{e.note}</div></div>)}
    </>}
  </div>;
}

function Teacher({uid}: any) {
  const [gs, setGs] = useState<any[]>([]), [as, setAs] = useState<any[]>([]), [at, setAt] = useState<any[]>([]), [name, setName] = useState(''), [f, setF] = useState<any>({groupId: '', topicId: 'xylem', due: '', mode: 'training', tries: 2}), [cm, setCm] = useState<any>({}), [msg, setMsg] = useState(''), [det, setDet] = useState<any>({}), [tpOpen, setTpOpen] = useState(false), [kst, setKst] = useState<any>(null), [wop, setWop] = useState<any>({});
  const toggle = async (t: any) => {
    if (det[t.id]) { const d = {...det}; delete d[t.id]; return setDet(d); }
    try {
      const a = as.find(x => x.id === t.assignmentId); const tp = a?.topicId;
      const qs = mk((await getDocs(query(collection(db, 'questions'), where('topicId', '==', tp)))).docs).sort((x: any, y: any) => x.order - y.order);
      const ks: any = {}; (await getDocs(query(collection(db, 'keys'), where('topicId', '==', tp)))).docs.forEach(k => { ks[k.id] = k.data(); });
      setDet({...det, [t.id]: {qs, ks}});
    } catch (e) { setMsg(msgOf(e)); }
  };
  const refresh = async () => {
    setGs(mk((await getDocs(query(collection(db, 'groups'), where('teacherId', '==', uid)))).docs));
    setAs(mk((await getDocs(query(collection(db, 'assignments'), where('teacherId', '==', uid)))).docs));
    setAt(mk((await getDocs(query(collection(db, 'attempts'), where('teacherId', '==', uid)))).docs));
  };
  useEffect(() => { refresh(); }, []);
  const act = async (fn: () => Promise<any>, ok: string) => { setMsg(''); try { await fn(); setMsg(ok); refresh(); } catch (e) { setMsg(msgOf(e)); } };
  const SETS: any = {xylem, cell, animals, human, eco: ecokz, photo, ecofact, success, redbook, nerve, reflex, sleep, chem, dna, micro, plantresp, plantrepro, animresp, animmove};
  // Сводка по ключам: сколько заданий темы загружено и сколько ещё не подтверждено
  const keyStat = async () => {
    const s: any = {}; (await getDocs(collection(db, 'keys'))).docs.forEach(k => {
      const t = k.data().topicId; if (!t) return; s[t] = s[t] || {n: 0, wait: 0}; s[t].n++; if (k.data().confirmed !== true) s[t].wait++; });
    setKst(s);
  };
  const openTopics = () => { const v = !tpOpen; setTpOpen(v); if (v && !kst) keyStat().catch(e => setMsg(msgOf(e))); };
  const seed = async (tp: string) => {
    const have = await getDocs(query(collection(db, 'keys'), where('topicId', '==', tp))); const ex = new Set(have.docs.map(d => d.id));
    const b = writeBatch(db);
    (SETS[tp] as any[]).forEach((q, i) => { const {answer, confirmed, ...pub} = q; b.set(doc(db, 'questions', q.id), {...pub, order: i});
      if (!ex.has(q.id)) b.set(doc(db, 'keys', q.id), {answer, confirmed: !!confirmed, topicId: tp}); }); // ключи и подтверждения уже загруженных заданий не трогаем
    await b.commit();
  };
  const confirmTopic = async (tp: string) => {
    const ks = await getDocs(query(collection(db, 'keys'), where('topicId', '==', tp))); if (!ks.size) throw new Error('Сначала загрузите задания темы');
    const b = writeBatch(db); ks.docs.forEach(k => b.update(doc(db, 'keys', k.id), {confirmed: true})); await b.commit();
  };
  const group = async () => { if (!name.trim()) throw new Error('Введите название группы');
    const code = 'BIO-' + Array.from(crypto.getRandomValues(new Uint8Array(3))).map(x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
    const r = await addDoc(collection(db, 'groups'), {name: name.trim(), code, teacherId: uid, createdAt: serverTimestamp()}); await setDoc(doc(db, 'groupCodes', code), {groupId: r.id, teacherId: uid}); };
  const assign = async () => {
    if (!f.groupId) throw new Error('Выберите группу');
    const ks = await getDocs(query(collection(db, 'keys'), where('topicId', '==', f.topicId)));
    if (!ks.size) throw new Error('Сначала загрузите задания');
    if (f.mode === 'control' && ks.docs.some(k => k.data().confirmed !== true)) throw new Error('Ключ требует проверки учителем');
    await addDoc(collection(db, 'assignments'), {groupId: f.groupId, teacherId: uid, topicId: f.topicId, due: f.due || null, dueAt: f.due ? Timestamp.fromDate(new Date(f.due + 'T23:59:59+05:00')) : null, mode: f.mode, tries: Math.min(5, Math.max(1, +f.tries || 1)), createdAt: serverTimestamp()});
  };
  const review = async (t: any, retry: boolean) => {
    const a = as.find(x => x.id === t.assignmentId); const ks = await getDocs(query(collection(db, 'keys'), where('topicId', '==', a.topicId)));
    let score = 0; const wrong: string[] = [];
    ks.docs.forEach(k => { if (t.answers[k.id] !== undefined && t.answers[k.id] === k.data().answer) score++; else wrong.push(k.id); });
    if (cm[t.id]?.trim()) await addDoc(collection(db, 'attempts', t.id, 'comments'), {text: cm[t.id].trim(), at: serverTimestamp()});
    await updateDoc(doc(db, 'attempts', t.id), {score, max: ks.size, wrong, status: retry ? 'На доработке' : 'Проверено'});
    if (retry) await updateDoc(doc(db, 'assignments', t.assignmentId), {tries: increment(1)});
  };
  return <div><h2>Кабинет учителя</h2>
    {msg && <div className="note">{msg}</div>}
    <div style={card}>
      <div className="frm">
        <label className="fl" style={{flex: '1 1 200px', maxWidth: 300}}>Новая группа
          <input placeholder="Например, 7Ә" value={name} onChange={e => setName(e.target.value)}/></label>
        <button onClick={() => act(group, 'Группа создана')}>Создать группу</button></div>
      {gs.length > 0 && <div className="mu" style={{marginTop: 8}}>Код для учеников: {gs.map((g, i) => <span key={g.id}>{i ? ' · ' : ''}{g.name} — <b>{g.code}</b></span>)}</div>}
      <div className="hr"/>
      <div className="frm">
        <label className="fl" style={{flex: '1 1 140px'}}>Группа
          <select value={f.groupId} onChange={e => setF({...f, groupId: e.target.value})}><option value="">Выберите</option>{gs.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}</select></label>
        <label className="fl" style={{flex: '2 1 230px'}}>Тема
          <select value={f.topicId} onChange={e => setF({...f, topicId: e.target.value})}>{Object.keys(SETS).map(tp => <option key={tp} value={tp}>{TOPIC_NAMES[tp]}</option>)}</select></label>
        <label className="fl" style={{flex: '0 1 165px'}}>Срок сдачи
          <input type="date" value={f.due} onChange={e => setF({...f, due: e.target.value})}/></label>
        <label className="fl" style={{flex: '0 1 150px'}}>Режим
          <select value={f.mode} onChange={e => setF({...f, mode: e.target.value})}><option value="training">Тренировка</option><option value="control">Контрольный</option></select></label>
        <label className="fl" style={{flex: '0 0 92px'}}>Попыток
          <input type="number" min={1} max={5} value={f.tries} onChange={e => setF({...f, tries: +e.target.value})}/></label>
        <button onClick={() => act(assign, 'Назначено')}>Назначить</button></div></div>
    <h3>Работы{at.length ? <span className="mu" style={{fontWeight: 400}}> · всего {at.length}, не проверено {at.filter(x => x.score == null).length}</span> : null}</h3>
    {!at.length && <div className="mu">Сданных работ пока нет.</div>}
    {at.map(t => <div key={t.id} style={{...card, margin: '6px 0', padding: '10px 14px'}}>
      <div className="bar"><div>{t.studentName} · попытка {t.n} <span className={'tag ' + (t.status === 'Проверено' ? 'ok' : t.status === 'На доработке' ? 'w' : '')}>{t.status}</span></div>
        <div><b>{t.score != null ? `${t.score}/${t.max}` : '—'}</b> <button className="s xs" onClick={() => setWop({...wop, [t.id]: !wop[t.id]})}>{wop[t.id] ? 'Свернуть' : 'Открыть'}</button></div></div>
      {wop[t.id] && <>
        <div><button className="s xs" onClick={() => toggle(t)}>{det[t.id] ? 'Скрыть ответы' : '👁 Посмотреть ответы'}</button></div>
        {det[t.id] && <AnswerSheet t={t} qs={det[t.id].qs} ks={det[t.id].ks}/>}
        <textarea placeholder="Комментарий" value={cm[t.id] || ''} onChange={e => setCm({...cm, [t.id]: e.target.value})}/>
        <button onClick={() => act(() => review(t, false), 'Проверено')}>Посчитать балл и отметить «Проверено»</button> <button className="s" onClick={() => act(() => review(t, true), 'На доработку')}>На доработку</button></>}</div>)}
    <h3>Настройка и аналитика</h3>
    <div style={card}>
      <div className="bar"><b>Темы для назначения группе</b>
        <button className="s xs" onClick={openTopics}>{tpOpen ? 'Свернуть' : `Открыть · ${Object.keys(SETS).length} тем`}</button></div>
      {!tpOpen && <div className="mu">Загрузка заданий темы и подтверждение ключей.</div>}
      {tpOpen && <><div className="sc"><table className="tpt"><thead><tr><th>Тема</th><th>Заданий</th><th>Ключи</th><th/></tr></thead><tbody>
        {Object.keys(SETS).map(tp => { const s = kst?.[tp];
          return <tr key={tp}><td>{TOPIC_NAMES[tp]}</td><td>{SETS[tp].length}</td>
            <td>{!kst ? '…' : !s ? <span className="tag">не загружены</span> : s.wait ? <span className="tag w">{s.wait} без подтв.</span> : <span className="tag ok">подтверждены</span>}</td>
            <td className="ac"><button className="xs" onClick={() => act(async () => { await seed(tp); await keyStat(); }, 'Задания загружены: ' + TOPIC_NAMES[tp])}>Загрузить</button>
              <button className="s xs" onClick={() => { if (confirm('Подтвердить ключи всех заданий этой темы? Ключи составлены Claude, делайте это после проверки.')) act(async () => { await confirmTopic(tp); await keyStat(); }, 'Ключи подтверждены: ' + TOPIC_NAMES[tp]); }}>Ключи ✓</button></td></tr>; })}
      </tbody></table></div>
      <div className="mu">Ключи всех тем, кроме «Ксилема и флоэма», составлены Claude: в контрольном режиме тему можно назначить только после подтверждения.</div></>}</div>
    <BankAdmin/>
    <BankResults/>
    <TeacherAnalytics uid={uid}/>
    </div>;
}

function AnswerSheet({t, qs, ks}: any) {
  const tx = (q: any, v: any) => v === undefined || v === null ? 'без ответа' : q.type === 'tf' ? (v ? 'Верно' : 'Неверно') : q.options?.[v];
  return <div style={{margin: '8px 0'}}>{qs.map((q: any, i: number) => { const v = t.answers?.[q.id], k = ks[q.id]?.answer, ok = v !== undefined && v === k;
    return <div key={q.id} style={{borderTop: '1px solid var(--bd)', padding: '6px 0'}}><b>{i + 1}.</b> {q.text}
      <div>Ответ ученика: <b style={{color: ok ? '#15803d' : '#c2410c'}}>{tx(q, v)}</b> {ok ? '✓' : '✗'}</div>
      {!ok && <div className="mu">Ключ: {tx(q, k)}{ks[q.id]?.confirmed === false ? ' (ключ не подтверждён)' : ''}</div>}</div>; })}</div>;
}

function BankResults() {
  const [list, setList] = useState<any[]>([]), [keys, setKeys] = useState<any>({}), [open, setOpen] = useState(false), [err, setErr] = useState('');
  const load = async () => {
    setErr('');
    try {
      setList(mk((await getDocs(collection(db, 'bankAttempts'))).docs).sort((x: any, y: any) => (y.createdAt?.seconds || 0) - (x.createdAt?.seconds || 0)));
      const k: any = {}; (await getDocs(query(collection(db, 'keys'), where('topicId', '==', 'bank')))).docs.forEach(d => { k[d.id] = d.data(); }); setKeys(k);
    } catch (e) { setErr(msgOf(e) + (msgOf(e).startsWith('Нет доступа') ? ': обновите правила Firebase (npx firebase-tools deploy --only firestore --project biobagdar)' : '')); }
  };
  return <div style={card}><div className="bar"><b>📊 Результаты олимпиадных вариантов</b>
    <button className="s xs" onClick={() => { if (!open) load(); setOpen(!open); }}>{open ? 'Свернуть' : 'Открыть'}</button></div>
    {open && <>{err && <div style={{color: '#c2410c'}}>{err}</div>}<button className="s" onClick={load}>Обновить</button>
      <div className="mu">Баллы считаются в браузере ученика по подтверждённым ключам и сохраняются при сдаче варианта.</div>
      <BankAttemptsList list={list} qsOf={(s: string, n: number) => itemsOf(s as any, n)} keyOfFor={() => (q: any) => ({answer: keys[q.id]?.answer ?? q.answer, expl: q.expl})} empty="Пока никто не сдавал варианты."/></>}</div>;
}
