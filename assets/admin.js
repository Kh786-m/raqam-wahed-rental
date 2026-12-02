/* Admin panel for the static rental site.
   - PIN (6 digits) -> PBKDF2-SHA256 -> AES-256-GCM decrypts the sealed fine-grained GitHub token
     (assets/admin-seal.json, made by tools/seal-admin.mjs). The token lives only in memory.
   - Edits are committed to data/items.json (+ photos) on main through the GitHub Git Data API.
     A GitHub Actions workflow then rebuilds pages / OG images / sitemap and deploys. */
(function () {
  'use strict';
  var API = window.ADMIN_API || 'https://api.github.com';
  var AAD = 'raqam-admin-v1';
  var IDLE_MS = 10 * 60 * 1000;
  var S = { token: null, repo: null, branch: 'main', data: null, local: {}, editing: null, photo: null, idle: null };
  var $ = function (id) { return document.getElementById(id); };
  var enc = new TextEncoder(), dec = new TextDecoder();

  function show(id) { ['lock', 'notcfg', 'boot', 'app'].forEach(function (x) { $(x).hidden = x !== id; }); }
  function b64d(s) { var b = atob(s), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  /* ---------- unlock ---------- */
  var seal = null;
  function failState() { try { return JSON.parse(localStorage.getItem('rw_admin_fail')) || { n: 0, until: 0 }; } catch (e) { return { n: 0, until: 0 }; } }
  function setFail(st) { try { localStorage.setItem('rw_admin_fail', JSON.stringify(st)); } catch (e) {} }
  var tick = null;
  function lockoutLoop() {
    clearInterval(tick);
    function upd() {
      var left = Math.ceil((failState().until - Date.now()) / 1000);
      if (left > 0) { $('pinBtn').disabled = true; $('pin').disabled = true; $('pinMsg').textContent = 'الرمز غير صحيح. انتظر ' + left + ' ثانية.'; }
      else { clearInterval(tick); $('pinBtn').disabled = false; $('pin').disabled = false; if (/انتظر/.test($('pinMsg').textContent)) $('pinMsg').textContent = ''; }
    }
    upd(); if (failState().until > Date.now()) tick = setInterval(upd, 500);
  }

  async function decrypt(pin) {
    var base = await crypto.subtle.importKey('raw', enc.encode(pin), 'PBKDF2', false, ['deriveKey']);
    var key = await crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: b64d(seal.salt), iterations: seal.iter }, base,
      { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
    var pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(seal.iv), additionalData: enc.encode(AAD) }, key, b64d(seal.ct));
    return JSON.parse(dec.decode(pt));
  }

  async function onPin(e) {
    e.preventDefault();
    var pin = $('pin').value.trim();
    if (!/^\d{6}$/.test(pin)) { $('pinMsg').textContent = 'الرمز 6 أرقام.'; return; }
    if (failState().until > Date.now()) return;
    $('pinBtn').disabled = true; $('pinMsg').textContent = 'جاري التحقق…';
    var p;
    try { p = await decrypt(pin); } catch (err) { p = null; }
    $('pin').value = '';
    if (!p || !p.token) {
      var st = failState(); st.n += 1; st.until = Date.now() + Math.min(60, Math.pow(2, st.n)) * 1000; setFail(st);
      $('pinBtn').disabled = false; $('pinMsg').textContent = 'الرمز غير صحيح.'; lockoutLoop(); return;
    }
    setFail({ n: 0, until: 0 });
    S.token = p.token; S.repo = p.repo; S.branch = p.branch || 'main';
    $('pinMsg').textContent = '';
    show('boot'); $('boot').innerHTML = '<p class="boot">جاري تحميل البيانات…</p>';
    try { await startApp(); } catch (err) {
      lock(); $('pinMsg').textContent = friendly(err);
    }
  }

  function lock() {
    S.token = null; S.data = null; S.editing = null; clearTimeout(S.idle);
    $('sheet').hidden = true; $('confirm').hidden = true; $('list').innerHTML = '';
    show('lock'); $('pinBtn').disabled = false; $('pin').disabled = false; lockoutLoop(); $('pin').focus();
  }
  function bumpIdle() { clearTimeout(S.idle); if (S.token) S.idle = setTimeout(lock, IDLE_MS); }

  /* ---------- GitHub API ---------- */
  function friendly(err) {
    var s = err && err.status;
    if (s === 401) return 'مفتاح النشر غير صالح أو منتهي. اطلب تجديده من المطوّر.';
    if (s === 403 || s === 404) return 'المفتاح لا يملك صلاحية الكتابة على مستودع الموقع.';
    if (s === 409 || s === 422) return 'الموقع تغيّر أثناء الحفظ. حاول مرة أخرى.';
    if (err && err.userMsg) return err.userMsg;
    return 'تعذّر الاتصال بـ GitHub. تأكد من الإنترنت وحاول مرة أخرى.';
  }
  async function gh(method, path, body, raw) {
    var url = API + path + (method === 'GET' ? (path.indexOf('?') < 0 ? '?' : '&') + '_=' + Date.now() : '');
    var headers = { Authorization: 'Bearer ' + S.token, Accept: raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json' };
    if (body) headers['Content-Type'] = 'application/json';
    var r = await fetch(url, { method: method, headers: headers, body: body ? JSON.stringify(body) : undefined });
    if (!r.ok) { var e = new Error('GitHub ' + r.status); e.status = r.status; throw e; }
    return raw ? r.text() : r.json();
  }
  var repoPath = function () { return '/repos/' + S.repo; };

  function serialize(d) {
    var L = function (x) { return '  ' + JSON.stringify(x); };
    return '{\n "categories": [\n' + d.categories.map(L).join(',\n') + '\n ],\n "items": [\n' + d.items.map(L).join(',\n') + '\n ]\n}\n';
  }

  async function startApp() {
    var repo = await gh('GET', repoPath());
    if (!repo.permissions || !repo.permissions.push) { var e = new Error('no push'); e.status = 403; throw e; }
    await reload();
    show('app'); bumpIdle(); render();
  }
  async function reload() {
    var head = await gh('GET', repoPath() + '/git/ref/heads/' + S.branch);
    var txt = await gh('GET', repoPath() + '/contents/data/items.json?ref=' + head.object.sha, null, true);
    S.data = JSON.parse(txt);
  }

  /* publish: builds ONE commit on top of the newest main. mutate() is applied to the freshly fetched
     data/items.json, so a concurrent change (e.g. the build bot) never gets overwritten. */
  async function publish(message, mutate, files) {
    setStatus('wait', 'جاري الحفظ…');
    var blobs = [];
    for (var i = 0; i < (files || []).length; i++) {
      var b = await gh('POST', repoPath() + '/git/blobs', { content: files[i].b64, encoding: 'base64' });
      blobs.push({ path: files[i].path, mode: '100644', type: 'blob', sha: b.sha });
    }
    var lastErr;
    for (var attempt = 0; attempt < 4; attempt++) {
      try {
        var head = await gh('GET', repoPath() + '/git/ref/heads/' + S.branch);
        var sha = head.object.sha;
        var commit = await gh('GET', repoPath() + '/git/commits/' + sha);
        var txt = await gh('GET', repoPath() + '/contents/data/items.json?ref=' + sha, null, true);
        var data = JSON.parse(txt);
        mutate(data);
        var tree = await gh('POST', repoPath() + '/git/trees', { base_tree: commit.tree.sha,
          tree: [{ path: 'data/items.json', mode: '100644', type: 'blob', content: serialize(data) }].concat(blobs) });
        var nc = await gh('POST', repoPath() + '/git/commits', { message: message, tree: tree.sha, parents: [sha] });
        await gh('PATCH', repoPath() + '/git/refs/heads/' + S.branch, { sha: nc.sha, force: false });
        S.data = data;
        return nc.sha;
      } catch (err) {
        lastErr = err;
        if (err.status !== 422 && err.status !== 409) throw err;   // only retry on ref races
      }
    }
    throw lastErr;
  }

  /* ---------- deploy status ---------- */
  var watchId = 0;
  function setStatus(kind, html) {
    var s = $('status'); s.hidden = !html; s.className = 'status' + (kind === 'ok' ? ' ok' : kind === 'err' ? ' err' : ''); s.innerHTML = html || '';
  }
  async function watch(sha) {
    var my = ++watchId, t0 = Date.now();
    setStatus('wait', 'تم الحفظ ✔ — سيظهر على الموقع خلال دقيقة أو دقيقتين. جاري النشر…');
    while (my === watchId && Date.now() - t0 < 6 * 60 * 1000) {
      await new Promise(function (r) { setTimeout(r, window.ADMIN_POLL_MS || 5000); });
      if (my !== watchId || !S.token) return;
      try {
        var runs = await gh('GET', repoPath() + '/actions/runs?head_sha=' + sha + '&per_page=5');
        var run = (runs.workflow_runs || [])[0];
        if (!run) continue;
        if (run.status === 'completed') {
          if (run.conclusion === 'success') setStatus('ok', 'تم النشر ✔ — التعديل ظاهر على الموقع (قد يلزم تحديث الصفحة).');
          else setStatus('err', 'فشل النشر ✘ — <a href="' + esc(run.html_url) + '" target="_blank" rel="noopener">تفاصيل</a>. التعديل محفوظ لكن لم يظهر بعد.');
          return;
        }
        setStatus('wait', 'تم الحفظ ✔ — جاري بناء الموقع ونشره (' + (run.status === 'queued' ? 'في الانتظار' : 'قيد التنفيذ') + ')…');
      } catch (e) { /* keep polling */ }
    }
    if (my === watchId) setStatus('wait', 'تم الحفظ ✔ — النشر ياخذ وقتاً أطول من المعتاد. افحص الموقع بعد قليل.');
  }

  /* ---------- list ---------- */
  function imgSrc(file) {
    if (!file) return '';
    if (S.local[file]) return S.local[file];
    return 'assets/img/' + file.replace(/\.(webp|jpg|jpeg|png)$/i, '') + '.webp';
  }
  function fmtPrice(p) { return p == null ? 'حسب الطلب' : Number(p).toLocaleString('en-US') + ' ر.س'; }
  function render() {
    var d = S.data, sel = $('catFilter'), cur = sel.value;
    sel.innerHTML = '<option value="">كل الأقسام</option>' + d.categories.map(function (c) { return '<option>' + esc(c.name) + '</option>'; }).join('');
    sel.value = cur;
    var q = $('search').value.trim().toLowerCase(), cat = sel.value;
    var rows = d.items.filter(function (it) {
      if (cat && it.cat !== cat) return false;
      if (!q) return true;
      return [it.name, it.nameEn, it.desc, it.descEn].join(' ').toLowerCase().indexOf(q) >= 0;
    });
    $('count').textContent = rows.length + ' من ' + d.items.length + ' معدة';
    $('list').innerHTML = rows.map(function (it) {
      return '<li><button type="button" class="item" data-id="' + it.id + '"><span class="thumb">' +
        (it.img ? '<img src="' + esc(imgSrc(it.img)) + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</span><span class="meta"><b>' + esc(it.name) +
        (it.hidden ? '<span class="badge">مخفية</span>' : '') + '</b><small>' + esc(it.cat) + '</small></span><span class="price">' + esc(fmtPrice(it.price)) + '</span></button></li>';
    }).join('');
  }

  /* ---------- edit sheet ---------- */
  function openSheet(item) {
    S.editing = item ? item.id : null; S.photo = { newFiles: null, removed: false, preview: null };
    var it = item || { name: '', nameEn: '', price: null, cat: S.data.categories[0].name, desc: '', descEn: '', img: null };
    $('sheetTitle').textContent = item ? 'تعديل: ' + item.name : 'معدة جديدة';
    $('fName').value = it.name; $('fNameEn').value = it.nameEn || ''; $('fPrice').value = it.price == null ? '' : it.price;
    $('fCat').innerHTML = S.data.categories.map(function (c) { return '<option>' + esc(c.name) + '</option>'; }).join('');
    $('fCat').value = it.cat; $('fDesc').value = it.desc || ''; $('fDescEn').value = it.descEn || '';
    $('fHidden').checked = !!it.hidden; $('delBtn').hidden = !item; $('formMsg').textContent = ''; $('formMsg').className = 'msg';
    $('photoFile').value = ''; paintPhoto(); $('sheet').hidden = false; $('saveBtn').disabled = false;
    $('fName').focus();
  }
  function currentImg() {
    var it = S.editing != null ? S.data.items.filter(function (x) { return x.id === S.editing; })[0] : null;
    return it ? it.img : null;
  }
  function paintPhoto() {
    var box = $('photoBox'), p = S.photo, src = null;
    if (p.preview) src = p.preview; else if (!p.removed && currentImg()) src = imgSrc(currentImg());
    box.innerHTML = src ? '<img alt="" src="' + esc(src) + '">' : 'بدون صورة';
    $('photoRemove').hidden = !src;
    $('photoHint').textContent = p.preview ? 'صورة جديدة (تُقص بنسبة 4:3 وتُصغّر تلقائياً). تُنشر عند الحفظ.' : p.removed ? 'ستُحذف الصورة عند الحفظ.' : 'صورك الخاصة لا تحتاج إلى ذكر مصدر.';
  }

  function toBlob(canvas, type, q) { return new Promise(function (res) { canvas.toBlob(res, type, q); }); }
  function blobB64(blob) { return new Promise(function (res, rej) { var r = new FileReader(); r.onload = function () { res(String(r.result).split(',')[1]); }; r.onerror = rej; r.readAsDataURL(blob); }); }
  async function loadBitmap(file) {
    if (window.createImageBitmap) { try { return await createImageBitmap(file, { imageOrientation: 'from-image' }); } catch (e) { /* fall through */ } }
    return new Promise(function (res, rej) { var im = new Image(); im.onload = function () { res(im); }; im.onerror = rej; im.src = URL.createObjectURL(file); });
  }
  async function processImage(file) {
    var bmp = await loadBitmap(file), W = bmp.width, H = bmp.height, sw = W, sh = H, sx = 0, sy = 0;
    if (W / H > 4 / 3) { sw = Math.round(H * 4 / 3); sx = Math.round((W - sw) / 2); } else { sh = Math.round(W * 3 / 4); sy = Math.round((H - sh) / 2); }
    var ow = Math.min(1200, sw), oh = Math.round(ow * 3 / 4);
    var c = document.createElement('canvas'); c.width = ow; c.height = oh;
    var g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, ow, oh); g.imageSmoothingQuality = 'high';
    g.drawImage(bmp, sx, sy, sw, sh, 0, 0, ow, oh);
    var jpg = await toBlob(c, 'image/jpeg', 0.85), webp = await toBlob(c, 'image/webp', 0.82);
    if (!jpg) throw new Error('jpeg');
    return { jpg: jpg, webp: webp && webp.type === 'image/webp' ? webp : null, preview: c.toDataURL('image/jpeg', 0.7) };
  }
  async function onPhoto() {
    var f = $('photoFile').files[0]; if (!f) return;
    if (!/^image\//.test(f.type)) { $('formMsg').textContent = 'اختر ملف صورة.'; return; }
    $('formMsg').textContent = 'جاري تجهيز الصورة…'; $('formMsg').className = 'msg ok';
    try { var r = await processImage(f); S.photo = { newFiles: r, removed: false, preview: r.preview }; $('formMsg').textContent = ''; paintPhoto(); }
    catch (e) { $('formMsg').className = 'msg'; $('formMsg').textContent = 'تعذّر قراءة الصورة. جرّب صورة JPG أو PNG.'; }
  }

  function slugify(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60); }

  async function onSave(e) {
    e.preventDefault();
    var msg = $('formMsg'); msg.className = 'msg'; msg.textContent = '';
    var name = $('fName').value.trim(), nameEn = $('fNameEn').value.trim(), desc = $('fDesc').value.trim(), descEn = $('fDescEn').value.trim();
    var ptxt = $('fPrice').value.trim(), price = null;
    if (!name) { msg.textContent = 'اكتب اسم المعدة بالعربي.'; return; }
    if (ptxt !== '') { if (!/^\d+$/.test(ptxt)) { msg.textContent = 'السعر أرقام صحيحة فقط (بدون كسور).'; return; } price = parseInt(ptxt, 10); }
    var cat = $('fCat').value, hidden = $('fHidden').checked, id = S.editing, photo = S.photo;
    $('saveBtn').disabled = true;
    var files = [], newImg;
    var existing = id != null ? S.data.items.filter(function (x) { return x.id === id; })[0] : null;
    var slugBase = existing ? existing.slug : (slugify(nameEn) || 'item-' + Date.now().toString(36));
    if (photo.newFiles) {
      var stem = slugBase + '-' + Date.now().toString(36);
      files.push({ path: 'assets/img/' + stem + '.jpg', b64: await blobB64(photo.newFiles.jpg) });
      if (photo.newFiles.webp) files.push({ path: 'assets/img/' + stem + '.webp', b64: await blobB64(photo.newFiles.webp) });
      newImg = stem + '.webp';
    }
    var label = name;
    var msgText = (existing ? 'Admin: edit "' + (existing.nameEn || existing.slug) + '"' : 'Admin: add "' + (nameEn || slugBase) + '"');
    if (existing) {
      var ch = [];
      if (existing.price !== price) ch.push('price ' + (existing.price == null ? 'on request' : existing.price) + ' -> ' + (price == null ? 'on request' : price));
      if ((existing.desc || '') !== desc || (existing.descEn || '') !== descEn) ch.push('description');
      if (existing.name !== name || (existing.nameEn || '') !== nameEn) ch.push('name');
      if (existing.cat !== cat) ch.push('category');
      if (!!existing.hidden !== hidden) ch.push(hidden ? 'hide' : 'show');
      if (photo.newFiles) ch.push('new photo'); else if (photo.removed) ch.push('remove photo');
      if (!ch.length) { msg.textContent = 'ما تغيّر شيء.'; $('saveBtn').disabled = false; return; }
      msgText += ': ' + ch.join(', ');
    }
    try {
      var sha = await publish(msgText, function (data) {
        var cur = id != null ? data.items.filter(function (x) { return x.id === id; })[0] : null;
        if (id != null && !cur) { var er = new Error('gone'); er.userMsg = 'هذه المعدة حُذفت من مكان آخر.'; throw er; }
        var target = cur;
        if (!cur) {
          var slug = slugBase, n = 2;
          while (data.items.some(function (x) { return x.slug === slug; })) slug = slugBase + '-' + (n++);
          target = { id: data.items.reduce(function (m, x) { return Math.max(m, x.id); }, 0) + 1, slug: slug };
          data.items.push(target);
        }
        target.name = name; target.nameEn = nameEn || name; target.cat = cat; target.price = price;
        target.desc = desc; target.descEn = descEn || desc;
        if (photo.newFiles) target.img = newImg; else if (photo.removed) target.img = null; else if (target.img === undefined) target.img = null;
        if (hidden) target.hidden = true; else delete target.hidden;
        var ordered = { id: target.id, slug: target.slug, name: target.name, nameEn: target.nameEn, cat: target.cat, price: target.price, img: target.img, desc: target.desc, descEn: target.descEn };
        if (target.hidden) ordered.hidden = true;
        data.items[data.items.indexOf(target)] = ordered;
      }, files);
      if (newImg) S.local[newImg] = photo.preview;
      $('sheet').hidden = true; render(); watch(sha);
    } catch (err) {
      msg.className = 'msg'; msg.textContent = friendly(err); $('saveBtn').disabled = false; setStatus('', '');
    }
  }

  function ask(title, text) {
    return new Promise(function (res) {
      $('cTitle').textContent = title; $('cText').textContent = text; $('confirm').hidden = false;
      var done = function (v) { $('confirm').hidden = true; $('cYes').onclick = $('cNo').onclick = null; res(v); };
      $('cYes').onclick = function () { done(true); }; $('cNo').onclick = function () { done(false); }; $('cNo').focus();
    });
  }
  async function onDelete() {
    var it = S.data.items.filter(function (x) { return x.id === S.editing; })[0]; if (!it) return;
    if (!await ask('حذف المعدة؟', 'سيتم حذف «' + it.name + '» نهائياً من الموقع مع صفحتها. للإخفاء المؤقت استخدم «إخفاء المعدة».')) return;
    $('saveBtn').disabled = true; $('delBtn').disabled = true;
    try {
      var id = it.id;
      var sha = await publish('Admin: delete "' + (it.nameEn || it.slug) + '"', function (data) {
        data.items = data.items.filter(function (x) { return x.id !== id; });
      });
      $('sheet').hidden = true; render(); watch(sha);
    } catch (err) { $('formMsg').textContent = friendly(err); $('saveBtn').disabled = false; }
    $('delBtn').disabled = false;
  }

  /* ---------- init ---------- */
  async function init() {
    try {
      var r = await fetch('assets/admin-seal.json?_=' + Date.now());
      seal = r.ok ? await r.json() : null;
    } catch (e) { seal = null; }
    if (!seal || !seal.configured || !seal.ct || !window.crypto || !crypto.subtle) { show('notcfg'); return; }
    $('pinForm').addEventListener('submit', onPin);
    $('pin').addEventListener('input', function () { this.value = this.value.replace(/\D/g, '').slice(0, 6); if (this.value.length === 6 && !$('pinBtn').disabled) $('pinForm').requestSubmit(); });
    $('lockBtn').addEventListener('click', lock);
    $('search').addEventListener('input', render); $('catFilter').addEventListener('change', render);
    $('addBtn').addEventListener('click', function () { openSheet(null); });
    $('list').addEventListener('click', function (e) {
      var b = e.target.closest('.item'); if (!b) return; var id = +b.dataset.id;
      openSheet(S.data.items.filter(function (x) { return x.id === id; })[0]);
    });
    $('closeSheet').addEventListener('click', function () { $('sheet').hidden = true; });
    $('editForm').addEventListener('submit', onSave); $('delBtn').addEventListener('click', onDelete);
    $('photoFile').addEventListener('change', onPhoto);
    $('photoRemove').addEventListener('click', function () { S.photo = { newFiles: null, removed: true, preview: null }; paintPhoto(); });
    ['click', 'keydown', 'touchstart'].forEach(function (ev) { document.addEventListener(ev, bumpIdle, { passive: true }); });
    show('lock'); lockoutLoop(); $('pin').focus();
  }
  init();
})();
