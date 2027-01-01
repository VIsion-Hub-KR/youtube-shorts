// 유튜브 스튜디오에서 숏츠를 올리고 확인한다.
// yt.py가 맨 앞에 `const JOB = {...};`를 붙여 `cab nodejs`(ELDO)로 실행한다. 마지막에 `RESULT {json}`을 출력한다.

const DIALOG = "ytcp-uploads-dialog";
const EDITOR = "ytcp-video-metadata-editor";

class StudioError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

// 업로드 창 위에 떠서 클릭을 가로막는 유튜브 안내 창. 확인(닫기)만 누르면 된다.
const BLOCKING_NOTICES = ["yt-trust-tiers-wizard-dialog"];
const squeezeText = (s) => (s || "").normalize("NFC").replace(/\s+/g, " ").trim();
const visible = (page, s) => page.evaluate((q) => !!document.querySelector(q)?.getClientRects().length, s);

async function dialogVideoId(page) {
  const link = `${DIALOG} a[href*="youtube.com/shorts/"], ${DIALOG} a[href*="youtu.be/"]`;
  await page.waitForFunction((s) => !!document.querySelector(s), link, { timeout: 60000 });
  return page.evaluate((s) => document.querySelector(s).href.split("/").pop(), link);
}

async function setText(page, selector, text, what) {
  await page.click(selector, { label: `${what} 입력` });
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.insertText(text);
  await page.waitForTimeout(600);
  const squeeze = (value) => value.normalize("NFC").replace(/\s+/g, " ").trim();
  const actual = await page.evaluate((s) => document.querySelector(s).innerText, selector);
  if (squeeze(actual) !== squeeze(text)) {
    throw new StudioError("TEXT_MISMATCH", `${what}이(가) 입력한 값과 다릅니다: ${squeeze(actual).slice(0, 80)}`);
  }
}

async function ensureChecked(page, name, what) {
  const radio = `${DIALOG} tp-yt-paper-radio-button[name="${name}"]`;
  const checked = () => page.evaluate((s) => document.querySelector(s)?.getAttribute("aria-checked"), radio);
  if ((await checked()) !== "true") {
    await page.click(radio, { label: what });
    await page.waitForTimeout(800);
  }
  if ((await checked()) !== "true") throw new StudioError("OPTION_NOT_SELECTED", `선택되지 않았습니다: ${what}`);
}

async function dismissBlockingNotices(page) {
  for (const notice of BLOCKING_NOTICES) {
    const closeButton = `${notice} ytcp-button#close-button`;
    const showing = await page.evaluate((s) => document.querySelector(s)?.offsetParent != null, closeButton);
    if (showing) {
      await page.click(closeButton, { label: "안내 닫기" });
      await page.waitForTimeout(1000);
    }
  }
}

// 브라우저가 NAS 파일을 처음 읽을 때 멈추는 일이 있었다(두 번째부터는 읽힌다).
// 유튜브에 넘기기 전에 빈 탭에서 파일 앞부분을 읽어 보고, 안 읽히면 다시 시도한다.
async function ensureReadable(task, path) {
  const READ_ATTEMPTS = 4;
  for (let attempt = 1; attempt <= READ_ATTEMPTS; attempt++) {
    const probe = await task.newPage();
    try {
      await probe.goto("about:blank");
      await probe.evaluate(() => {
        document.body.innerHTML = '<input type="file" id="probe">';
      });
      await probe.setInputFiles("#probe", [path]);
      const readable = await probe.evaluate(() => {
        const file = document.querySelector("#probe").files[0];
        if (!file) return false;
        const read = file.slice(0, 4).arrayBuffer().then(() => true, () => false);
        const timeout = new Promise((resolve) => setTimeout(() => resolve(false), 8000));
        return Promise.race([read, timeout]);
      });
      if (readable) return;
    } catch {
      // 읽기가 멈추면 evaluate가 시간 초과로 끝난다. 다음 시도로 넘어간다.
    } finally {
      await probe.close();
    }
  }
  throw new StudioError("FILE_UNREADABLE", `브라우저가 파일을 읽지 못했습니다(NAS 연결 확인): ${path}`);
}

// 업로드 창이 뜬 직후에 파일을 넘기면 창이 받지 않고 그대로 있는 일이 있었다.
// 파일 선택 버튼이 보일 때까지 기다렸다가 넘기고, 창이 넘어가지 않으면 다시 넘긴다.
async function startUpload(task, page) {
  await ensureReadable(task, JOB.videoPath);
  const pickerShowing = () =>
    page.evaluate((d) => document.querySelector(`${d} ytcp-uploads-file-picker #select-files-button`)?.offsetParent != null, DIALOG);
  if (!(await pickerShowing())) {
    await page.click('button[aria-label="만들기"]', { label: "만들기 메뉴" });
    await page.click('tp-yt-paper-item[test-id="upload"]', { label: "동영상 업로드" });
    await page.waitForFunction(
      (d) => document.querySelector(`${d} ytcp-uploads-file-picker #select-files-button`)?.offsetParent != null,
      DIALOG,
      { timeout: 15000 },
    );
  }
  const input = `${DIALOG} ytcp-uploads-file-picker input[name="Filedata"]`;
  const HANDOFF_ATTEMPTS = 4;
  for (let attempt = 1; attempt <= HANDOFF_ATTEMPTS; attempt++) {
    await page.waitForTimeout(2500);
    await page.setInputFiles(input, [JOB.videoPath]);
    for (let waited = 0; waited < 20; waited += 2) {
      await page.waitForTimeout(2000);
      if (!(await pickerShowing())) return;
    }
  }
  throw new StudioError("UPLOAD_NOT_STARTED", "업로드 창이 영상 파일을 받지 않았습니다");
}

// 숏츠는 동영상 탭이 아니라 쇼츠 탭에 있다. 동영상 탭만 보면 중복을 놓친다.
async function openList(page) {
  await page.goto(`https://studio.youtube.com/channel/${JOB.channelId}/videos/short`);
  await page.waitForTimeout(4000);
  const url = await page.url();
  if (url.includes("accounts.google.com")) throw new StudioError("LOGIN_REQUIRED", "유튜브 로그인이 필요합니다");
  if (!url.includes(JOB.channelId)) throw new StudioError("WRONG_CHANNEL", `다른 채널이 열렸습니다: ${url}`);
  await page.waitForFunction(() => document.querySelectorAll("ytcp-video-row").length > 0, undefined, { timeout: 30000 });
  await page.waitForTimeout(2500);
  return page.evaluate(() =>
    [...document.querySelectorAll("ytcp-video-row")].map((r) => {
      const cell = (c) => (r.querySelector(".tablecell-" + c)?.innerText || "").replace(/\s+/g, " ").trim();
      const link = r.querySelector('a[href*="/video/"]')?.getAttribute("href") || r.querySelector('img[src*="/vi"]')?.src || "";
      return {
        id: (link.match(/\/video\/([^/]+)/) || link.match(/\/vi(?:_webp)?\/([^/]+)\//) || [])[1] || null,
        title: (r.querySelector("#video-title")?.textContent || "").trim().normalize("NFC"),
        visibility: cell("visibility"),
        restrictions: cell("restrictions"),
        date: cell("date"),
      };
    }),
  );
}

async function next(page) {
  await page.click(`${DIALOG} #next-button`, { label: "다음" });
  await page.waitForTimeout(3000);
}

// 적합성 평가. 체크 칸은 겉을 누르면 반응이 없어 안쪽 #checkbox를 화면 안으로 옮겨 누른다. 제출하면 되돌릴 수 없다.
async function rate(page) {
  const box = `${DIALOG} ytcp-checkbox-lit.all-none-checkbox #checkbox`;
  if (!(await visible(page, box))) throw new StudioError("NO_RATING_STEP", "적합성 단계가 보이지 않습니다");
  const on = () => page.evaluate((s) => document.querySelector(s).getAttribute("aria-checked") === "true", box);
  for (let i = 0; i < 4 && !(await on()); i++) {
    await page.evaluate((s) => document.querySelector(s).scrollIntoView({ block: "center" }), box);
    await page.waitForTimeout(700);
    await page.click(box, { label: "해당 사항 없음" });
    await page.waitForTimeout(1500);
  }
  if (!(await on())) throw new StudioError("RATING_NOT_CHECKED", "해당 사항 없음이 체크되지 않았습니다");
  await page.click(`${DIALOG} #submit-questionnaire-button`, { label: "평가 제출" });
  await page.waitForTimeout(3500);
}

// 관련 동영상에 본편을 연결한다. 시청자가 눌러서 본편으로 가는 링크다. 설명란 주소는 눌리지 않는다.
async function linkMain(page) {
  const add = `${DIALOG} #shorts-content-links-add-button`;
  if (!(await visible(page, add))) throw new StudioError("NO_LINK_STEP", "관련 동영상 단계가 보이지 않습니다");
  await page.click(add, { label: "관련 동영상 추가" });
  await page.waitForFunction(
    () => [...document.querySelectorAll("ytcp-video-pick-dialog ytcp-entity-card")].some((e) => e.getClientRects().length),
    undefined,
    { timeout: 20000 },
  );
  await page.waitForTimeout(1500);
  const count = await page.evaluate((title) => {
    const q = (s) => s.normalize("NFC").replace(/\s+/g, " ");
    const cards = [...document.querySelectorAll("ytcp-video-pick-dialog ytcp-entity-card")].filter((e) => e.getClientRects().length && q(e.innerText).includes(q(title)));
    cards.forEach((e) => e.setAttribute("data-pick", "main"));
    return cards.length;
  }, JOB.main.title);
  if (count !== 1) throw new StudioError("MAIN_NOT_FOUND", `본편 카드가 ${count}개입니다`);
  await page.click('[data-pick="main"]', { label: "본편 선택" });
  await page.waitForTimeout(3000);
  if (!squeezeText(await page.evaluate((d) => document.querySelector(d).innerText, DIALOG)).includes(squeezeText(JOB.main.title))) {
    throw new StudioError("MAIN_NOT_LINKED", "본편 연결이 보이지 않습니다");
  }
}

// JOB.schedule = {date: "2027. 1. 2.", time: "오후 8:00"}. 스튜디오는 한국 시간으로 보여 준다.
async function schedule(page) {
  const C = `${DIALOG} #second-container`;
  const mark = () =>
    page.evaluate(() => {
      const i = [...document.querySelectorAll("ytcp-date-picker input")].find((e) => e.getClientRects().length);
      if (i) i.setAttribute("data-pick", "date");
      return !!i;
    });
  if (!(await visible(page, `${C} #datepicker-trigger`))) {
    await page.click(`${DIALOG} #second-container-expand-button`, { label: "예약 펼치기" });
    await page.waitForTimeout(2000);
  }
  if (!(await mark())) {
    await page.click(`${C} #datepicker-trigger`, { label: "날짜" });
    await page.waitForTimeout(1500);
    if (!(await mark())) throw new StudioError("NO_CALENDAR", "달력이 열리지 않았습니다");
  }
  const put = async (selector, value, label) => {
    await page.click(selector, { label });
    await page.keyboard.press("ControlOrMeta+A");
    await page.keyboard.insertText(value);
    await page.keyboard.press("Enter");
    await page.waitForTimeout(1500);
  };
  await put('[data-pick="date"]', JOB.schedule.date, "날짜 입력");
  await put(`${C} #time-of-day-container input`, JOB.schedule.time, "시각 입력");
  const r = await page.evaluate(
    (c) => ({
      date: document.querySelector(c + " #datepicker-trigger").innerText.trim(),
      time: document.querySelector(c + " #time-of-day-container input").value,
      fromPrivate: document.querySelector(c + " #publish-from-private").getAttribute("aria-checked"),
      button: document.querySelector("ytcp-uploads-dialog #done-button").innerText.trim(),
    }),
    C,
  );
  if (r.date !== JOB.schedule.date || r.time !== JOB.schedule.time || r.fromPrivate !== "true" || r.button !== "예약") {
    throw new StudioError("SCHEDULE_MISMATCH", `예약 값이 다릅니다: ${JSON.stringify(r)}`);
  }
}

async function save(page) {
  await page.click(`${DIALOG} #done-button`, { label: JOB.schedule ? "예약" : "저장" });
  await page.waitForTimeout(5000);
  for (let i = 0; i < 20; i++) {
    const state = await page.evaluate(() => {
      const shown = (e) => e && e.getClientRects().length > 0;
      document.querySelectorAll('[data-pick="ok"]').forEach((e) => e.removeAttribute("data-pick"));
      for (const n of ["ytcp-prechecks-warning-dialog", "ytcp-uploads-still-processing-dialog", "ytcp-video-share-dialog"]) {
        const b = [...document.querySelectorAll(n + " ytcp-button")].filter(shown).find((e) => ["확인", "닫기"].includes(e.innerText.trim()));
        if (b) {
          b.setAttribute("data-pick", "ok");
          return "NOTICE";
        }
      }
      return shown(document.querySelector("ytcp-uploads-dialog #done-button")) ? "WAIT" : "CLOSED";
    });
    if (state === "CLOSED") return;
    if (state === "NOTICE") await page.click('[data-pick="ok"]', { label: "확인" });
    await page.waitForTimeout(2000);
  }
  throw new StudioError("SAVE_NOT_CONFIRMED", "업로드 창이 닫히지 않았습니다. verify로 먼저 확인하세요");
}

// 적합성 단계부터 끝까지. 이어 하기(resume)도 여기부터 한다.
async function afterDetails(page) {
  await rate(page);
  await next(page);
  await linkMain(page);
  await next(page);
  await next(page);
  if (JOB.schedule) await schedule(page);
  else await ensureChecked(page, JOB.visibility, "공개 범위");
  await page.screenshot({ path: `${JOB.dir}/${JOB.key}_저장 직전.jpg`, format: "jpeg" });
  await save(page);
}

async function upload(task, page) {
  const fs = await import("fs");
  if (fs.existsSync(JOB.idFile)) throw new StudioError("ALREADY_UPLOADED", "이미 올린 번호가 있습니다. resume나 verify를 쓰세요");
  const same = (await openList(page)).filter((r) => r.title === JOB.title || r.title === JOB.fileTitle);
  if (same.length) throw new StudioError("SAME_TITLE", `같은 제목이 이미 있습니다: ${same.map((r) => r.id).join(", ")}`);
  await startUpload(task, page);
  const id = await dialogVideoId(page);
  fs.writeFileSync(JOB.idFile, id); // 번호가 나오는 즉시 적는다. 뒤에서 멈춰도 다시 올리지 않는다
  await dismissBlockingNotices(page);
  await setText(page, `${DIALOG} #title-textarea #textbox`, JOB.title, "제목");
  await setText(page, `${DIALOG} #description-textarea #textbox`, JOB.description, "설명");
  await ensureChecked(page, "VIDEO_MADE_FOR_KIDS_NOT_MFK", "아동용 아님");
  await next(page);
  await afterDetails(page);
  return { id };
}

// 멈춘 업로드 창을 제목으로 찾는다. 적합성 단계부터는 창에 영상 주소가 보이지 않는다.
async function findDialog(task) {
  for (const tab of await task.tabs()) {
    if (!tab.label || !tab.url.includes("studio.youtube.com")) continue;
    const page = task.page(tab.label);
    const head = await page.evaluate((d) => document.querySelector(d)?.innerText.trim().split("\n")[0] || "", DIALOG).catch(() => "");
    if (squeezeText(head) === JOB.title) return page;
  }
  throw new StudioError("NO_DIALOG", "열린 업로드 창을 찾지 못했습니다");
}

async function openEditor(page) {
  await page.goto(`https://studio.youtube.com/video/${JOB.videoId}/edit`);
  await page.waitForFunction((s) => !!document.querySelector(s)?.innerText.trim(), `${EDITOR} #title-textarea #textbox`, { timeout: 30000 });
  await page.waitForTimeout(3000);
  return page.evaluate((editor) => {
    const text = (s) => (document.querySelector(s)?.innerText || "").normalize("NFC").replace(/\s+/g, " ").trim();
    return {
      title: text(`${editor} #title-textarea #textbox`),
      description: text(`${editor} #description-textarea #textbox`),
      visibility: text("ytcp-video-metadata-visibility"),
      link: text("#linked-video-editor-link"),
      images: [...document.querySelectorAll(`${editor} ytcp-video-thumbnail-editor img`)].filter((i) => i.getClientRects().length).map((i) => i.src.slice(0, 120)),
      dirty: !document.querySelector("ytcp-button#save").hasAttribute("disabled"),
    };
  }, EDITOR);
}

// 유튜브의 프레임 선택 창은 자동으로 뽑은 세 장만 준다. 원하는 화면은 그림 파일로 올린다.
async function cover(page) {
  const before = await openEditor(page);
  if (before.title !== JOB.title || before.dirty) throw new StudioError("WRONG_VIDEO", `편집 화면이 다릅니다: ${before.title}`);
  await page.setInputFiles(`${EDITOR} ytcp-thumbnail-uploader input#file-loader`, [JOB.cover]);
  await page.waitForFunction(
    (e) => !!document.querySelector(`${e} ytcp-video-thumbnail-editor img[src^="data:image"]`) && !document.querySelector("ytcp-button#save").hasAttribute("disabled"),
    EDITOR,
    { timeout: 30000 },
  );
  await page.waitForTimeout(1500);
  await page.click("ytcp-button#save", { label: "저장" });
  await page.waitForFunction(() => document.querySelector("ytcp-button#save")?.hasAttribute("disabled"), undefined, { timeout: 30000 });
  await page.waitForTimeout(2500);
  const saved = await openEditor(page);
  if (saved.images[0] === before.images[0]) throw new StudioError("COVER_UNCHANGED", "표지가 바뀌지 않았습니다");
  return saved;
}

async function verify(page) {
  const r = await openEditor(page);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${JOB.dir}/${JOB.key}_확인.jpg`, format: "jpeg" });
  return r;
}

const task = await taskSpace(JOB.space);
let page = null;
let out = { ok: false };
try {
  if (JOB.op === "done") {
    await task.done();
    out = { ok: true };
  } else if (JOB.op === "resume") {
    page = await findDialog(task);
    await afterDetails(page);
    out = { ok: true };
  } else {
    page = await task.newPage();
    if (JOB.op === "list") out = { ok: true, rows: await openList(page) };
    else if (JOB.op === "upload") out = { ok: true, ...(await upload(task, page)) };
    else if (JOB.op === "cover") out = { ok: true, ...(await cover(page)) };
    else if (JOB.op === "verify") out = { ok: true, ...(await verify(page)) };
    else throw new StudioError("UNKNOWN_OP", JOB.op);
  }
  // 멈춘 업로드 창은 resume로 이어야 하므로 성공했을 때만 탭을 닫는다
  if (page) await page.close();
} catch (e) {
  out = { ok: false, code: e.code || "ERROR", message: String(e.message || e).slice(0, 400) };
  if (page) await page.screenshot({ path: `${JOB.dir}/${JOB.key}_멈춤.jpg`, format: "jpeg" }).catch(() => {});
  if (page && !["upload", "resume"].includes(JOB.op)) await page.close().catch(() => {});
}
console.log("RESULT " + JSON.stringify(out));
