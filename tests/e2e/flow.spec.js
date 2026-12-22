const {
  test,
  expect,
} = require("../../frontend/node_modules/@playwright/test");
for (const width of [390, 1280])
  test("explore " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 830 });
    let reads = 0;
    page.on("request", (r) => {
      if (r.url().includes("/replays/")) reads++;
    });
    await page.route("**/api/years/*", async route => {
      const res = await route.fetch();
      const json = await res.json();
      json.data.emoji = Array.from("😂🥹💜🌈😎🍕✨🔥🙌🎧", (emoji,i)=>[emoji,1000-i*100]);
      await route.fulfill({response:res,json});
    });
    await page.goto("/");
    const click = (t) =>
      page
        .getByRole("button", { name: t, exact: true })
        .click({ timeout: 4000 });
    await expect(page.locator(".hero")).toBeVisible();
    await page.screenshot({ path: "/tmp/demo" + width + ".png" });
    await page.getByRole("button", { name: /Play Wrapped/ }).click();
    await click("Pause");
    await page.keyboard.press("ArrowRight");
    await click("Next ›");
    await click("Skip to reveal");
    await page.keyboard.press("Escape");
    await click("People");
    expect(reads).toBe(0);
    await expect(page.getByText("Peak moment",{exact:true})).toHaveCount(0);
    await page.locator(".moments button").first().click();
    await expect(page.locator(".thread small").first()).toBeVisible();
    expect(reads).toBe(1);
    await click("Close ×");
    await click("Share summary ↗");
    await expect(page.getByRole("checkbox")).toBeChecked();
    const dl = page.waitForEvent("download");
    await click("Save PNG ↓");
    expect((await dl).suggestedFilename()).toContain("wrapped-");
    await click("Close ×");
    await click("Activity");
    await expect(page.locator(".moments button").first()).toContainText(
      "After midnight",
    );
    await expect(page.getByText("Median first reply")).toBeVisible();
    const rotation = page.getByRole("list", {name:"Most used emojis"});
    await expect(rotation.locator("li")).toHaveCount(10);
    await expect(rotation.locator("[data-top=true]")).toContainText("1,000");
    expect(await rotation.evaluate(el=>el.offsetHeight < 230 && el.scrollWidth <= el.clientWidth)).toBe(true);
    await expect(page.locator(".moments button:not(.reel-toggle)")).toHaveCount(3);
    await page.getByText(/Show .* more moments/).click();
    await click("Show fewer moments");
    await page.locator(".month-chart button").first().click();
    await expect(page.locator(".month-chart button").first()).toHaveAttribute("aria-pressed","true");
    const cloud = page.getByRole("group", { name: "Top vocabulary" });
    await cloud.getByRole("button", { name: "on my way" }).click();
    await expect(page.locator(".vocabulary + div")).toHaveText(/“on my way” in [0-9,]+ sent messages/);
    expect(await cloud.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    await expect(page.locator(".heat button")).toHaveCount(168);
    await expect(page.locator(".signals").first()).toBeVisible();
    await page.locator(".moments button").first().click();
    await expect(page.locator(".thread [data-focus=true]")).toHaveCount(1);
    await click("Close ×");
    await click("Groups");
    await expect(page.locator(".member .signals").first()).toBeVisible();
    await page.locator(".member").first().waitFor();
    await click("Settings");
    await expect(page.getByRole("button", { name: "Generate AI Yearbook" })).toHaveCount(0);
    let result = null;
    const sent = [];
    let failOnce = true;
    await page.route("**/ai", async route => {
      const res = await route.fetch();
      const json = await res.json();
      await route.fulfill({response:res, json:{...json, configured:true, result}});
    });
    await page.route("**/ai/generate", async route => {
      if (failOnce) {
        failOnce = false;
        return route.fulfill({status:502,json:{detail:"Fictional provider failure"}});
      }
      sent.push(route.request().postDataJSON());
      result = {inputs:10, outputs:2, cost:0.001, yearbook:{roast:"Fictional result",friendships:{}}};
      await route.fulfill({json:result});
    });
    await click("Home");
    await click("AI Yearbook");
    await page.getByText(/Friendship stories/).click();
    const options=page.locator(".insights details input");
    await expect(options.nth(5)).toBeDisabled();
    await options.first().uncheck();
    await expect(options.nth(5)).toBeEnabled();
    await click("AI Yearbook");
    await expect(options.first()).toBeHidden();
    await click("AI Yearbook");
    await expect(options.first()).not.toBeChecked();
    await options.first().check();
    if (width === 390)
      await page.getByLabel("Include conversations with selected friends").uncheck();
    await expect(page.getByText(/Preview locally|View prompt|new calls/)).toHaveCount(0);
    expect(sent).toHaveLength(0);
    await click("Generate AI Yearbook");
    await expect(page.getByRole("alert")).toContainText("Fictional provider failure");
    await expect(page.getByRole("alert")).toBeInViewport();
    await click("Generate AI Yearbook");
    await expect(page.getByRole("alert")).toHaveCount(0);
    await expect(page.getByText("Fictional result")).toBeVisible();
    await expect(page.getByRole("button", {name:"View AI Yearbook"})).toBeVisible();
    expect(sent).toHaveLength(1);
    expect(sent[0].confirmed).toBe(true);
    expect(sent[0].conversations).toBe(width !== 390);
    expect(sent[0].friends.sort()).toEqual([0,1,2,3,4]);
    await expect(page.locator(".insights pre")).toHaveCount(0);
    await click("Regenerate");
    await expect(page.getByLabel("Include conversations with selected friends")).toBeChecked({checked:width!==390});
    await click("Back to results");
    expect(sent).toHaveLength(1);
    await page.unroute("**/ai");
    await click("Settings");
    // The next viewport uses this same demo snapshot and its replay IDs.
    const refreshed = page.waitForResponse(
      (r) => r.url().endsWith("/refresh") && r.request().method() === "POST",
    );
    await click("Refresh Wrapped");
    expect((await refreshed).ok()).toBe(true);
    await expect(page.getByRole("button", { name: "Refresh Wrapped" })).toBeEnabled();
  });
test("AI stays out of exports and appears on the selected friendship", async ({
  page,
}) => {
  let saved;
  const posts = [];
  page.on("request", r => { if (r.method() === "POST") posts.push(r.url()); });
  await page.route("**/ai", async route => {
    const res = await route.fetch();
    const json = await res.json();
    json.configured = true;
    json.result = {yearbook:saved, inputs:100, outputs:30, cost:0.001};
    await route.fulfill({response:res,json});
  });
  await page.route("**/api/years/*", async (route) => {
    const res = await route.fetch();
    const json = await res.json();
    saved = json.data.yearbook = {
      personality: "Night courier",
      description: "You never sleep.",
      roast: "Midnight again.",
      friendships: {
        0: {
          title: "The arc",
          story: "May was busy.",
          insideJoke: "Cereal counts as soup.",
          yourPersonality:"Early riser",theirPersonality:"Night owl",dynamic:"You take turns.",
          controversial:"A bold breakfast opinion.",
          sources: { local2: {localTitle:"😂 Got a laugh",localCaption:"The highlighted text got a laugh reaction.", date:"01-04",time:"12:34",line:401,focus:1}, insideJoke: { date: "01-02", focus: 10, line: 10 },controversial:{date:"01-03",focus:0,line:1,mine:false} },
          roast: "Get some sleep.",
        },
      },
    };
    await route.fulfill({ response: res, json });
  });
  await page.goto("/");
  await page.getByRole("button", {name:"View AI Yearbook"}).click();
  await expect(page.locator(".insights")).toContainText("Midnight again.");
  await expect(page.getByRole("button", { name: "Generate AI Yearbook" })).toHaveCount(0);
  await expect(page.getByText("Delete AI results and cache")).toHaveCount(0);
  await page.getByText("Regenerate", {exact:true}).click();
  await expect(page.getByText("Friendship stories · 1 of 5 selected")).toBeVisible();
  await expect(page.getByRole("button", { name: "Generate AI Yearbook" })).toBeVisible();
  await page.getByText("Back to results").click();
  expect(posts).toEqual([]);
  await page.getByRole("button", {name:"Settings",exact:true}).click();
  await expect(page.getByText("Delete AI results and cache")).toBeVisible();
  await page.getByRole("button", { name: "Activity", exact: true }).click();
  await expect(page.locator(".yearbook")).toContainText("Night courier");
  await page.getByRole("button", { name: "People", exact: true }).click();
  await expect(page.locator(".duo")).toContainText("May was busy.");
  await expect(page.locator(".duo")).toContainText("Cereal counts as soup.");
  await expect(page.locator(".duo-profiles")).toContainText("Early riser");
  await expect(page.locator(".duo-moment")).toHaveCount(3);
  await expect(page.getByText("Memorable quotes")).toHaveCount(0);
  await page.route("**/replays/ai-0-controversial", route=>route.fulfill({json:[{mine:false,who:"Sam",text:"Breakfast is a lifestyle.",time:"08:00"}]}));
  await expect(page.locator(".original-text")).toHaveCount(0);
  await expect(page.locator(".duo-roast")).toContainText("Get some sleep.");
  await expect(page.locator(".duo")).toContainText("Got a laugh");
  await expect(page.locator(".moment-caption")).toContainText("laugh reaction");
  await expect(page.locator(".duo-profiles > div")).toHaveCount(2);
  await page.getByText("Show original").click();
  await expect(page.locator(".original-text")).toContainText("Breakfast is a lifestyle.");
  await page.getByText("Hide original").click();
  await expect(page.locator(".original-text")).toHaveCount(0);
  await page.route("**/replays/ai-0-insideJoke", route=>route.fulfill({json:Array.from({length:21},(_,i)=>({
    mine:i%2===0,who:i%2===0?"You":"Sam",focus:i===15,text:i===15?"Is cereal soup?":"Breakfast chat",time:"08:00"
  }))}));
  await page.getByText("View exchange").first().click();
  await expect(page.locator(".thread [data-focus=true]")).toContainText("Is cereal soup?");
  await expect(page.locator(".thread [data-focus=true]")).toBeInViewport();
  await expect(page.locator(".thread > div")).toHaveCount(21);
  await expect(page.locator("dialog button")).toHaveCount(1);
  await page.getByText("Close ×").click();
  await expect(page.locator(".timeline>div")).toHaveCount(12);
  const selection = {friends:[0],refreshFriend:0,conversations:true};
  await page.route("**/ai/prepare", async route => {
    expect(route.request().postDataJSON()).toEqual(selection);
    await route.fulfill({json:{approval:"fixture",sponsor:null,cached:false}});
  });
  await page.route("**/ai/generate", async route => {
    expect(route.request().postDataJSON()).toEqual({...selection,approval:"fixture",confirmed:true});
    saved.friendships[0].title = "Revised arc";
    await route.fulfill({json:{yearbook:saved}});
  });
  await page.getByRole("button",{name:"Regenerate this report"}).click();
  await expect(page.locator(".duo h2")).toHaveText("Revised arc");
  expect(posts).toHaveLength(2);
  await page.getByRole("button", { name: "Home", exact: true }).click();
  await page.getByRole("button", { name: /Play Wrapped/ }).click();
  for (let i = 0; i < 8; i++) await page.keyboard.press("ArrowRight");
  await expect(page.locator(".story")).toContainText("Revised arc");
  await expect(page.locator(".story").getByText("Share")).toHaveCount(0);
});

test("quiz reveals, score and replay respect reduced motion", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route("**/api/years/*", async route => {
    const response = await route.fetch();
    const json = await response.json();
    json.data.emoji = [["🌟", 12], ["🎧", 8], ["🍕", 4]];
    await route.fulfill({ response, json });
  });
  await page.goto("/");
  const story = page.getByRole("dialog", {name:"Wrapped"});
  await page.getByRole("button", {name:/Play Wrapped/}).click();
  await expect(story.locator(".bubble-pair")).toContainText("received");
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("ArrowRight");
  await story.getByText("Skip to reveal").click();
  await expect(story.locator(".month-chart span")).toHaveCount(12);
  const next = story.getByRole("button",{name:"Next ›"});
  for(let i=0;i<30 && await next.count();i++) {
    const choice=story.getByRole("button",{name:"🌟"});
    if(await choice.count()){
      await choice.click();
      await expect(story.getByText("You called it!")).toBeVisible();
      await expect(story.locator(".emoji-podium li")).toHaveCount(3);
      await expect(story.locator(".starburst")).toHaveCount(0);
    }
    await next.click();
  }
  await expect(story.getByText(/1 of 1 correct/)).toBeVisible();
  await story.getByText("Play again").click();
  await expect(story.locator(".bubble-pair")).toBeVisible();
  await expect(story.getByText(/1 of 1 correct/)).toHaveCount(0);
});
