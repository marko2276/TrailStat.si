import {
  createTrailInUi,
  expect,
  expectNoHorizontalScroll,
  expectTotals,
  fillHike,
  hikeCard,
  nav,
  signedInPage,
  test,
  unique,
  uniqueEmail,
} from "./helpers";

test("a hike back the same way counts the trail twice, and its time once", async ({ browser }) => {
  const { page, problems } = await signedInPage(browser, uniqueEmail("back"));
  await page.clock.setFixedTime(new Date("2026-05-10T10:00:00+02:00"));
  const name = unique("Back Krvavec");

  await page.goto("/");
  await nav(page, "Trails");
  await page.getByRole("link", { name: "Create manually or from a file" }).click();
  await createTrailInUi(page, { name, km: "6", gain: "900" });
  await expect(page.getByRole("heading", { name })).toBeVisible();

  await nav(page, "Hikes");
  await page.getByRole("link", { name: "Record a hike" }).click();
  await fillHike(page, { trail: name, date: "2026-05-02", time: "08:00", hours: "2", minutes: "0" });
  const back = page.getByRole("checkbox", { name: "I came back the same way" });
  await expect(back).not.toBeChecked();
  await back.check();

  // The pop-up says the time is the ascent only, and fits the screen.
  await page.getByRole("button", { name: "More about coming back the same way" }).click();
  const note = page.getByRole("note");
  await expect(note).toContainText("the time of the ascent only");
  await expect(note.locator("strong")).toHaveCSS("font-weight", "700");
  await expectNoHorizontalScroll(page);
  await note.screenshot({ path: `results/there-and-back-info-${test.info().project.name}.png` });
  await page.keyboard.press("Escape");
  await expect(note).toBeHidden();
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page).toHaveURL(/\/hikes$/);

  const card = hikeCard(page, name);
  await expect(card).toContainText("there and back");
  await expect(card).toContainText("12 km");
  await expect(card).toContainText("2 hr");

  // A manual trail has no descent, so the climb counts once.
  await nav(page, "Statistics");
  await expectTotals(page, {
    hikes: "1",
    distance: "12 km",
    elevation: "900 m",
    time: "2 hr",
    average: "2 hr",
  });

  // Undone in an edit, the trail counts once.
  await nav(page, "Hikes");
  await card.getByRole("link", { name: "Edit" }).click();
  await expect(back).toBeChecked();
  await back.uncheck();
  await page.getByRole("button", { name: "Save" }).click();
  await expect(card).toContainText("6 km");
  await expect(card).not.toContainText("there and back");
  expect(problems).toEqual([]);
});
