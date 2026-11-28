// Shared helpers for the T/L dashboard pages.
const TL = (() => {
  const TH = ['ม.ค.','ก.พ.','มี.ค.','เม.ย.','พ.ค.','มิ.ย.','ก.ค.','ส.ค.','ก.ย.','ต.ค.','พ.ย.','ธ.ค.'];
  const PARTNERS = [
    { key: 'G100', name: 'G100' }, { key: 'Gunkul', name: 'Gunkul' },
    { key: 'Ratch', name: 'Ratch (RPE)' }, { key: 'EGCO', name: 'EGCO' }
  ];
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (iso) => {
    if (!iso) return 'TBC';
    if (iso === 'DONE') return 'DONE';
    const d = new Date(iso + 'T00:00:00Z');
    return d.getUTCDate() + ' ' + TH[d.getUTCMonth()] + ' ' + String((d.getUTCFullYear() + 543) % 100).padStart(2, '0');
  };
  const LABEL = { done: 'เสร็จ', late: 'ล่าช้า', due: 'ครบกำหนดวันนี้', wip: 'กำลังดำเนินการ', todo: 'ยังไม่ถึง', tbc: 'TBC', na: 'N/A' };
  const badge = (s) => {
    let t = LABEL[s.status] || s.status;
    if (s.status === 'late' && s.delay) t += ' +' + s.delay + ' วัน';
    if (s.status === 'done' && s.delay > 0) return `<span class="badge b-late">เสร็จช้า +${s.delay} วัน</span>`;
    if (['todo', 'due', 'wip'].includes(s.status) && s.slip > 0) return `<span class="badge b-tbc">${esc(t)} · เลื่อน +${s.slip} วัน</span>`;
    return `<span class="badge b-${s.status}">${esc(t)}</span>`;
  };
  const current = (p) => p.steps.find((s) => ['late', 'due', 'wip', 'todo'].includes(s.status)) || null;
  const nextAfter = (p, cur) => {
    if (!cur) return null;
    const i = p.steps.indexOf(cur);
    return p.steps.slice(i + 1).find((s) => ['late', 'due', 'wip', 'todo'].includes(s.status)) || null;
  };
  const lateSteps = (p) => p.steps.filter((s) => s.status === 'late');
  const health = (p) => {
    if (lateSteps(p).length) return 'red';
    const c = current(p);
    if (!c) return 'grey';
    if (c.slip > 0) return 'amber';
    return 'green';
  };
  const phase = (p, s) => (p.ntp_step && s.n >= p.ntp_step ? 'post' : 'pre');
  const progress = (p) => {
    const real = p.steps.filter((s) => s.status !== 'na');
    const pre = real.filter((s) => phase(p, s) === 'pre'), post = real.filter((s) => phase(p, s) === 'post');
    const d = (a) => a.filter((s) => s.status === 'done').length;
    return { preDone: d(pre), preTot: pre.length, postDone: d(post), postTot: post.length };
  };
  const params = () => new URLSearchParams(location.search);
  async function load() {
    const r = await fetch('data.json?v=' + Date.now(), { cache: 'no-store' });
    return r.json();
  }
  function state(data) {
    const q = params();
    let code = q.get('p');
    let proj = data.projects.find((p) => p.code === code);
    let partner = q.get('partner') || (proj ? proj.partner : 'G100');
    if (!proj) proj = data.projects.find((p) => p.partner === partner) || data.projects[0];
    return { partner: proj.partner, code: proj.code };
  }
  function setUrl(st) {
    const u = new URL(location.href);
    u.searchParams.set('partner', st.partner); u.searchParams.set('p', st.code);
    history.replaceState(null, '', u);
  }
  return { PARTNERS, esc, fmt, badge, current, nextAfter, lateSteps, health, phase, progress, load, state, setUrl, LABEL };
})();
