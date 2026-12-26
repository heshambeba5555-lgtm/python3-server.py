// يربط الواجهة بقاعدة البيانات: تحميل عند الفتح وحفظ تلقائي بعد كل تعديل
(async () => {
  const stores = { PERIODS, STAFF, EMPTY_ROOMS, DIST_ROWS, SENIOR_GROUPS, HALLS,
                   SETTINGS, ATTENDANCE: state.attendanceDraft };
  let saved;
  try {
    const res = await fetch('/api/data');
    if (!res.ok) throw new Error();
    saved = await res.json();
  } catch {
    showToast('تعذر تحميل البيانات. أعد تشغيل البرنامج ثم حدّث الصفحة');
    return;
  }
  for (const [key, value] of Object.entries(saved)) {
    const target = stores[key];
    if (Array.isArray(target)) target.splice(0, target.length, ...value);
    else Object.assign(target, value);
  }

  const last = {};
  for (const key in stores) last[key] = JSON.stringify(stores[key]);

  let queue = Promise.resolve();
  function save() {
    for (const key in stores) {
      const body = JSON.stringify(stores[key]);
      if (body === last[key]) continue;
      last[key] = body;
      queue = queue.then(async () => {
        const res = await fetch('/api/data/' + key, {
          method: 'PUT', headers: { 'Content-Type': 'application/json' }, body, keepalive: body.length < 30000
        });
        if (!res.ok) throw new Error();
      }).catch(() => {
        last[key] = null;
        showToast('لم يتم الحفظ. تأكد أن البرنامج ما زال يعمل');
      });
    }
  }

  const draw = render;
  render = () => { draw(); save(); };
  document.addEventListener('change', save);
  render();
})();
