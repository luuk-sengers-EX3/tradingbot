import { test } from '@playwright/test';
import path from 'path';
import fs from 'fs';

const screenshotsDir = path.join(__dirname, '../../../instructions/screenshots');

test.beforeAll(() => {
  fs.mkdirSync(screenshotsDir, { recursive: true });
});

test('screenshot - dashboard', async ({ page }) => {
  await page.goto('/');
  await page.waitForTimeout(2000);
  await page.screenshot({ path: path.join(screenshotsDir, '01-dashboard.png'), fullPage: true });
});

test('screenshot - market feed', async ({ page }) => {
  await page.goto('/market');
  await page.waitForTimeout(3000);
  await page.screenshot({ path: path.join(screenshotsDir, '02-market-feed.png'), fullPage: true });
});

test('screenshot - reasoning', async ({ page }) => {
  await page.goto('/reasoning');
  await page.waitForTimeout(2000);
  await page.screenshot({ path: path.join(screenshotsDir, '03-reasoning.png'), fullPage: true });
});

test('screenshot - settings', async ({ page }) => {
  await page.goto('/settings');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, '04-settings.png'), fullPage: true });
});

test('screenshot - bots', async ({ page }) => {
  await page.goto('/bots');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, '05-bots.png'), fullPage: true });
});

test('screenshot - backtest', async ({ page }) => {
  await page.goto('/backtest');
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, '06-backtest.png'), fullPage: true });
});
