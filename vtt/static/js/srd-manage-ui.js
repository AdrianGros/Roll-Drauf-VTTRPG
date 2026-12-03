globalThis.VTTUi ||= (source,parameters={}) => globalThis.VTTI18n?.literal(source,parameters) ?? source.replace(/\{([a-zA-Z0-9_]+)\}/g,(m,k)=>Object.prototype.hasOwnProperty.call(parameters,k)?String(parameters[k]):m);
globalThis.VTTUiHTML ||= source => globalThis.VTTUi(source).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/* Management of an SRD character sheet: companions plus duplicate, archive and rebuild-as-draft.
 * Relies on the global `auth` of character-sheet.html.
 *
 * FV01 S4 (rules language). Labels, buttons, confirmations, sharing controls and statuses are bound to
 * their authored sources through VTTI18n.module() and follow the rules language in place: a switch never
 * calls render(), changes confirmations or companion state, replaces inputs or initiates a write.
 * Companion values, campaign names, the share URL and server messages stay literal without a language
 * claim. Statuses and confirmations are stored as sources/descriptors, never as resolved strings. */
(function () {
  'use strict';

  const own = (object, key) => !!object && Object.prototype.hasOwnProperty.call(object, key);
  // Authored sources; resolved in the rules language whenever they are bound.
  const FIELDS = [
    ['name', "Name", 'text', 60], ['kind', "Art (z. B. Wolf, Familiar)", 'text', 40], ['speed', "Bewegung", 'text', 40],
    ['hpCurrent', "TP aktuell", 'number', 9999], ['hpMax', "TP max.", 'number', 9999], ['ac', "RK", 'number', 50],
  ];
  const ERRORS = {
    forbidden: "Dafür fehlt dir die Berechtigung.",
    in_campaign: "Nimm den Charakter zuerst aus der Kampagne, bevor du ihn archivierst.",
    draft_limit: "Es sind höchstens 25 offene Entwürfe möglich. Verwirf zuerst einen Entwurf.",
    too_many_companions: "Höchstens 20 Begleiter.",
    invalid_companion: "Ein Begleiter ist unvollständig oder zu lang.",
    ability_method_not_allowed: "Diese Kampagne erlaubt die Attributsmethode dieses Charakters nicht.",
  };
  // The known API codes of VTTI18n.error (display-preferences.js), as authored sources.
  const KNOWN_ERRORS = {
    not_found: 'Das wurde nicht gefunden.', 'not found': 'Das wurde nicht gefunden.',
    version_conflict: 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.', 'source-changed': 'Der Eintrag wurde inzwischen geändert. Bitte neu laden.',
    table_context_required: 'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.', table_context_invalid: 'Bitte über den Kampagnen-Hub erneut am Tisch Platz nehmen.',
    request_in_progress: 'Die Aktion wird noch verarbeitet. Bitte kurz warten.', action_catalog_changed: 'Die verfügbaren Aktionen haben sich geändert. Bitte neu laden.',
  };
  const GENERIC_FAILURE = 'Die Aktion ist fehlgeschlagen.';

  let state = null;
  // Server `canEdit` stays the authority; the sheet's local lock / explicit view can only remove it.
  const canEdit = () => Boolean(state && state.canEdit) && globalThis.SheetLock?.locked !== true;

  const rules = () => globalThis.VTTI18n?.module?.() || null;
  const rulesLocale = () => (rules()?.locale?.() === 'en' ? 'en' : 'de');

  // A literal element: user, stored or server text, shown as is, without a language claim.
  function element(tag, className, literal) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (literal !== undefined) node.textContent = String(literal ?? '');
    return node;
  }

  // Binds the text of a fresh leaf (no element children) to an authored source.
  function bindLeaf(node, source, params = {}) {
    const R = rules();
    if (R) R.setText(node, source, params);
    else node.textContent = globalThis.VTTUi(source, params);
    return node;
  }

  function bindAttr(node, attribute, source, params = {}) {
    const R = rules();
    if (R) R.setAttr(node, attribute, source, params);
    else node.setAttribute(attribute, globalThis.VTTUi(source, params));
    return node;
  }

  const text = (tag, className, source, params) => bindLeaf(element(tag, className), source, params);

  function button(source, className, onClick) {
    const node = element('button', className || 'srd-man-btn');
    node.type = 'button';
    bindLeaf(node, source);
    node.addEventListener('click', onClick);
    return node;
  }

  // The <label> wrapper is never bound; its first child span owns the text.
  function field(source, className = 'srd-man-field') {
    const wrap = element('label', className);
    wrap.append(text('span', 'srd-man-field-label', source));
    return wrap;
  }

  function base(path) {
    return `/api/srd-creator/characters/${state.character.id}${path}`;
  }

  // A failure as a descriptor: a panel or known API code shows its authored text in the rules language.
  // Otherwise the server message stays literal without a language claim: alone in German rules, after the
  // authored generic sentence in English rules; without a message the generic sentence is shown.
  function failure(error) {
    const code = typeof error?.apiError === 'string' ? error.apiError : '';
    if (code && own(ERRORS, code)) return { kind: 'failure', code, source: ERRORS[code] };
    if (code && own(KNOWN_ERRORS, code)) return { kind: 'failure', code, source: KNOWN_ERRORS[code] };
    const message = typeof error?.apiMessage === 'string' ? error.apiMessage.trim() : '';
    return { kind: 'failure', code: code || 'unknown', message };
  }

  function failureNode(content) {
    const box = element('span');
    box.dataset.manError = content.code || 'unknown';
    if (content.source) {
      box.append(text('span', '', content.source));
      return box;
    }
    if (!content.message) {
      box.append(text('span', '', GENERIC_FAILURE));
      return box;
    }
    // Toggled by the sheet's locale-only sync on a switch; never rebuilt.
    const lead = element('span');
    lead.dataset.sheetLocaleOnly = 'en';
    lead.hidden = rulesLocale() !== 'en';
    lead.append(text('span', '', GENERIC_FAILURE), document.createTextNode(' '));
    const server = element('span', '', content.message);
    server.dataset.manServerMessage = '';
    box.append(lead, server);
    return box;
  }

  // content: '' | authored source (string) | {source, params} | failure descriptor.
  function setStatus(content, isError) {
    const node = document.getElementById('srdManageStatus');
    if (!node) return;
    rules()?.clear?.(node);
    node.replaceChildren();
    node.className = `srd-man-status${isError ? ' is-error' : ''}`;
    if (!content) return;
    if (content.kind === 'failure') node.append(failureNode(content));
    else if (typeof content === 'string') node.append(text('span', '', content));
    else node.append(text('span', '', content.source, content.params || {}));
  }

  function blankCompanion() {
    return { id: null, name: '', kind: '', speed: '', hpCurrent: 0, hpMax: 0, ac: 10, attacks: '', notes: '' };
  }

  function companionCard(companion, index) {
    const card = element('div', 'srd-man-card');
    card.dataset.index = String(index);
    const grid = element('div', 'srd-man-grid');
    FIELDS.forEach(([key, source, type, limit]) => {
      const wrap = field(source);
      const input = element('input', 'srd-man-input');
      input.type = type;
      input.dataset.field = key;
      if (type === 'number') { input.min = '0'; input.max = String(limit); input.step = '1'; } else input.maxLength = limit;
      input.value = companion[key] ?? ''; // user value: literal
      input.disabled = !canEdit();
      input.addEventListener('input', () => { companion[key] = type === 'number' ? (input.value === '' ? 0 : Number(input.value)) : input.value; });
      wrap.append(input);
      grid.append(wrap);
    });
    card.append(grid);
    [['attacks', "Angriffe", 500], ['notes', "Notizen", 2000]].forEach(([key, source, limit]) => {
      const wrap = field(source);
      const area = element('textarea', 'srd-man-input');
      area.rows = 2;
      area.maxLength = limit;
      area.dataset.field = key;
      area.value = companion[key] || '';
      area.disabled = !canEdit();
      area.addEventListener('input', () => { companion[key] = area.value; });
      wrap.append(area);
      card.append(wrap);
    });
    if (canEdit()) {
      card.append(button('Begleiter entfernen', 'srd-man-btn srd-man-danger', () => {
        state.companions.splice(index, 1);
        render();
      }));
    }
    return card;
  }

  async function saveCompanions() {
    try {
      const result = await auth.makeAuthRequest(base('/companions'), 'PUT', { companions: state.companions });
      state.companions = result.companions;
      render();
      setStatus('Begleiter gespeichert.', false);
    } catch (error) {
      setStatus(failure(error), true);
    }
  }

  async function act(path, body, onDone) {
    try {
      const result = await auth.makeAuthRequest(base(path), 'POST', body);
      onDone(result);
    } catch (error) {
      state.confirm = null;
      render();
      setStatus(failure(error), true);
    }
  }

  // A confirmation stores its authored sources; the bound warning and button follow the rules language.
  function confirmRow(confirm, container, id, onCancel) {
    container.append(text('div', 'srd-man-warn', confirm.text));
    const yes = button(confirm.yes, 'srd-man-btn srd-man-primary', confirm.run);
    yes.id = id;
    container.append(yes, button('Abbrechen', 'srd-man-btn', onCancel));
  }

  function actionBar() {
    const bar = element('div', 'srd-man-actions');
    if (state.confirm) {
      confirmRow(state.confirm, bar, 'srdManageConfirm', () => { state.confirm = null; render(); });
      return bar;
    }
    const ask = (text, yes, run) => () => { state.confirm = { text, yes, run }; render(); };
    const duplicate = button('Duplizieren', 'srd-man-btn', ask(
      'Eine eigenständige Kopie mit Inventar und Begleitern anlegen? Avatar und Kampagne werden nicht kopiert.',
      'Ja, duplizieren',
      () => act('/duplicate', undefined, (result) => { window.location.href = `/character-sheet?id=${result.character.id}`; }),
    ));
    duplicate.id = 'srdManageDuplicate';
    const archive = button(state.archived ? 'Wiederherstellen' : 'Archivieren', 'srd-man-btn', ask(
      state.archived ? 'Den Charakter wieder in die Liste aufnehmen?' : 'Den Charakter archivieren? Er verschwindet aus der Liste und bleibt im Archiv der Charakterseite erhalten.',
      state.archived ? 'Ja, wiederherstellen' : 'Ja, archivieren',
      () => act('/archive', { archived: !state.archived }, (result) => {
        state.archived = result.archived;
        state.confirm = null;
        if (result.archived) { window.location.href = '/characters'; return; }
        render();
        setStatus('Wiederhergestellt.', false);
      }),
    ));
    archive.id = 'srdManageArchive';
    if (!state.archived && state.inCampaign) {
      archive.disabled = true;
      bindAttr(archive, 'title', 'Nimm den Charakter zuerst aus der Kampagne.');
    }
    const rebuild = button('Neuaufbau als Entwurf', 'srd-man-btn', ask(
      'Aus diesem Charakter einen Entwurf im Regelwerk-Ersteller anlegen? Der Charakter bleibt unverändert; aus dem Entwurf entsteht ein zweiter Charakter.',
      'Ja, Entwurf anlegen',
      () => act('/to-draft', undefined, (result) => { window.location.href = `/srd-creator?draft=${result.draft.id}`; }),
    ));
    rebuild.id = 'srdManageRebuild';
    bar.append(duplicate, archive, rebuild);
    return bar;
  }

  function shareUrl() {
    return `${window.location.origin}/shared-sheet#${state.sharing.token}`;
  }

  async function putCampaign(value) {
    try {
      const campaign_id = value === '' ? null : Number(value);
      await auth.makeAuthRequest(`/api/characters/${state.character.id}/campaign`, 'PUT', { campaign_id });
      state.campaignId = campaign_id;
      state.inCampaign = Boolean(campaign_id);
      render();
      setStatus(campaign_id ? 'Der Charakter ist der Kampagne zugeordnet.' : 'Der Charakter ist keiner Kampagne mehr zugeordnet.', false);
    } catch (error) {
      setStatus(failure(error), true);
    }
  }

  async function putSharing(body, doneSource) {
    try {
      state.sharing = await auth.makeAuthRequest(base('/sharing'), 'PUT', body);
      state.shareConfirm = null;
      render();
      setStatus(doneSource, false);
    } catch (error) {
      state.shareConfirm = null;
      render();
      setStatus(failure(error), true);
    }
  }

  function partyLink() {
    const link = text('a', 'srd-man-btn srd-man-link', 'Gruppenübersicht');
    link.href = `/party?campaign=${state.campaignId}`;
    link.id = 'srdManageParty';
    return link;
  }

  function campaignBlock() {
    const block = element('div', 'srd-man-block');
    block.append(text('div', 'srd-sheet-subtitle', 'Kampagne und Teilen'));
    const row = element('div', 'srd-man-actions');
    const wrap = field('Kampagne');
    const select = element('select', 'srd-man-input');
    select.id = 'srdManageCampaign';
    const none = element('option');
    none.value = '';
    select.append(bindLeaf(none, 'Keine Kampagne'));
    state.campaigns.forEach((campaign) => {
      const option = element('option');
      option.value = String(campaign.id);
      // Campaign names are user text (literal); only the placeholder for an unlisted campaign is authored.
      if (campaign.authored) bindLeaf(option, campaign.authored);
      else option.textContent = String(campaign.name ?? '');
      select.append(option);
    });
    select.value = state.campaignId ? String(state.campaignId) : '';
    wrap.append(select);
    const assign = button('Zuordnung speichern', 'srd-man-btn', () => putCampaign(select.value));
    assign.id = 'srdManageAssign';
    row.append(wrap, assign);
    if (state.campaignId) row.append(partyLink());
    block.append(row);

    const share = element('div', 'srd-man-actions');
    if (state.shareConfirm) {
      confirmRow(state.shareConfirm, share, 'srdManageShareConfirm', () => { state.shareConfirm = null; render(); });
    } else if (state.sharing && state.sharing.enabled) {
      const label = field('Link zur schreibgeschützten Ansicht (jeder mit dem Link sieht Werte, Zauber und Ausrüstung)', 'srd-man-field srd-man-grow');
      const url = element('input', 'srd-man-input');
      url.id = 'srdManageShareUrl';
      url.readOnly = true;
      url.value = shareUrl();
      url.addEventListener('focus', () => url.select());
      label.append(url);
      share.append(label);
      const copy = button('Link kopieren', 'srd-man-btn', async () => {
        try { await navigator.clipboard.writeText(url.value); setStatus('Link kopiert.', false); } catch (error) { url.select(); setStatus('Kopieren nicht möglich. Der Link ist markiert.', true); }
      });
      copy.id = 'srdManageShareCopy';
      const again = button('Neuen Link erzeugen', 'srd-man-btn', () => {
        state.shareConfirm = { text: 'Der bisherige Link funktioniert danach nicht mehr. Neuen Link erzeugen?', yes: 'Ja, neuen Link',
          run: () => putSharing({ enabled: true, regenerate: true }, 'Neuer Link erzeugt. Der alte Link ist ungültig.') };
        render();
      });
      again.id = 'srdManageShareRegenerate';
      const off = button('Freigabe beenden', 'srd-man-btn srd-man-danger', () => {
        state.shareConfirm = { text: 'Der Link zeigt den Charakter danach nicht mehr. Freigabe beenden?', yes: 'Ja, beenden',
          run: () => putSharing({ enabled: false }, 'Freigabe beendet.') };
        render();
      });
      off.id = 'srdManageShareOff';
      share.append(copy, again, off);
    } else if (state.sharing) {
      const on = button('Link zur Ansicht freigeben', 'srd-man-btn', () => putSharing({ enabled: true }, 'Freigabe aktiv. Jeder mit dem Link kann den Charakter ansehen.'));
      on.id = 'srdManageShareOn';
      share.append(on, text('span', 'srd-man-hint', 'Öffentlich heißt hier: jeder mit dem Link. Notizen, Hintergrund und dein Name bleiben verborgen.'));
    }
    block.append(share);
    return block;
  }

  function applyTheme(themeId, themes) {
    const found = (themes || []).find((t) => t.id === themeId);
    if (!found) return;
    document.body.dataset.srdTheme = found.id;
    document.body.style.setProperty('--srd-accent', found.accent);
  }

  async function download(path, fallbackName, retry = true) {
    const response = await fetch(base(path), { credentials: 'include', headers: window.Auth.buildHeaders('GET', false) });
    if (response.status === 401 && retry && await window.Auth.refreshAccessToken()) return download(path, fallbackName, false);
    if (!response.ok) throw new Error(String(response.status));
    const disposition = response.headers.get('Content-Disposition') || '';
    const match = /filename="([^"]+)"/.exec(disposition);
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement('a');
    link.href = url;
    link.download = match ? match[1] : fallbackName;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }

  async function runDownload(path, fallbackName, doneSource) {
    setStatus('Wird erstellt …', false);
    try { await download(path, fallbackName); setStatus(doneSource, false); } catch (error) { setStatus('Der Download ist fehlgeschlagen. Bitte versuche es erneut.', true); }
  }

  async function putTheme(themeId) {
    try {
      const result = await auth.makeAuthRequest(base('/appearance'), 'PUT', { theme: themeId });
      state.appearance = result;
      applyTheme(result.theme, result.themes);
      render();
      setStatus('Farbe gespeichert.', false);
    } catch (error) { setStatus(failure(error), true); }
  }

  function appearanceBlock() {
    const block = element('div', 'srd-man-block');
    block.append(text('div', 'srd-sheet-subtitle', 'Darstellung, Export und Druck'));
    const row = element('div', 'srd-man-actions');
    const pdf = button('Als PDF drucken', 'srd-man-btn srd-man-primary', () => runDownload('/pdf', 'charakterbogen.pdf', 'PDF erstellt.'));
    pdf.id = 'srdManagePdf';
    row.append(pdf);
    if (canEdit()) {
      const json = button('Als Datei sichern (JSON)', 'srd-man-btn', () => runDownload('/export', 'charakter.rollcharakter.json', 'Sicherung erstellt. Du kannst sie unter „Charaktere erstellen“ wieder einlesen.'));
      json.id = 'srdManageExport';
      row.append(json);
    }
    block.append(row);

    return block;
  }

  function render() {
    const root = document.getElementById('srdManage');
    if (!root) return;
    root.replaceChildren();
    root.append(text('div', 'srd-sheet-subtitle', 'Begleiter und Verwaltung'));
    const status = element('div', 'srd-man-status');
    status.id = 'srdManageStatus';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    root.append(status);

    const list = element('div', 'srd-man-list');
    state.companions.forEach((companion, index) => list.append(companionCard(companion, index)));
    if (!state.companions.length) list.append(text('div', 'srd-man-hint', 'Keine Begleiter eingetragen (Tierbegleiter, Vertraute, Beschworene, Gefolge).'));
    root.append(list);
    root.append(appearanceBlock());
    if (canEdit()) {
      const row = element('div', 'srd-man-actions');
      const add = button('Begleiter hinzufügen', 'srd-man-btn', () => {
        if (state.companions.length >= state.max) { setStatus({ kind: 'failure', code: 'too_many_companions', source: ERRORS.too_many_companions }, true); return; }
        state.companions.push(blankCompanion());
        render();
      });
      add.id = 'srdManageAddCompanion';
      const save = button('Begleiter speichern', 'srd-man-btn srd-man-primary', saveCompanions);
      save.id = 'srdManageSaveCompanions';
      row.append(add, save);
      root.append(row);
      root.append(campaignBlock());
      root.append(actionBar());
    } else if (state.campaignId) {
      const row = element('div', 'srd-man-actions');
      row.append(partyLink());
      root.append(row);
    }
  }

  /* Redraws from the loaded state after the sheet's lock changed; nothing is fetched or saved. */
  window.renderSrdManage = () => { if (state) render(); };

  window.loadSrdManage = async function (character) {
    const root = document.getElementById('srdManage');
    if (!root) return;
    try {
      const result = await auth.makeAuthRequest(`/api/srd-creator/characters/${character.id}/companions`);
      state = {
        character, companions: result.companions, max: result.maxCompanions, canEdit: result.canEdit, archived: result.archived,
        inCampaign: result.inCampaign, campaignId: result.campaignId, confirm: null, shareConfirm: null, campaigns: [], sharing: null,
      };
      if (state.canEdit) {
        try { state.campaigns = (await auth.makeAuthRequest('/api/campaigns/mine'))?.campaigns || []; } catch (error) { /* optional */ }
        try { state.sharing = await auth.makeAuthRequest(base('/sharing')); } catch (error) { /* optional */ }
        if (state.campaignId && !state.campaigns.some((c) => c.id === state.campaignId)) state.campaigns.push({ id: state.campaignId, name: null, authored: 'Aktuelle Kampagne' });
      }
      try {
        state.appearance = await auth.makeAuthRequest(base('/appearance'));
        applyTheme(state.appearance.theme, state.appearance.themes);
      } catch (error) { /* optional */ }
      render();
    } catch (error) {
      root.replaceChildren(text('div', 'sheet-empty', 'Begleiter und Verwaltung konnten nicht geladen werden.'));
    }
  };
})();
