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
    await page.goto("/");
    const click = (t) =>
      page
        .getByRole("button", { name: t, exact: true })
        .click({ timeout: 4000 });
    await expect(page.locator(".hero")).toBeVisible();
    await page.screenshot({ path: "/tmp/demo" + width + ".png" });
    await page.locator(".hero button").click();
    await click("Pause");
    await page.keyboard.press("ArrowRight");
    await click("Next ›");
    await click("Skip to reveal");
    await page.keyboard.press("Escape");
    await click("People");
    expect(reads).toBe(0);
    await page.locator("article button").click();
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
    await expect(page.locator(".moments button").first()).toContainText("After midnight");
    await expect(page.getByText("Median first reply")).toBeVisible();
    await expect(page.locator(".heat button")).toHaveCount(168);
    await expect(page.locator(".signals").first()).toBeVisible();
    await page.locator(".moments button").first().click();
    await expect(page.locator(".thread [data-focus=true]")).toHaveCount(1);
    await click("Close ×");
    await click("Groups");
    await expect(page.locator(".member .signals").first()).toBeVisible();
    await page.locator(".member").first().waitFor();
    await click("Settings");
    await click("Preview locally");
    await expect(page.locator(".insights pre")).toContainText('"clips": []');
    await page.locator(".insights summary").click();
    await page.locator(".insights input").first().check();
    await expect(page.locator(".insights pre")).toHaveCount(0);
    await click("Preview locally");
    await expect(page.locator(".insights pre")).toContainText('"lines"');
    await click("Cancel");
    await click("Refresh Wrapped");
  });
