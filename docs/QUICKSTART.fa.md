<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# شروع سریع

این راهنمای کوتاه نشان می‌دهد چطور روی هر پلتفرم با NaaB Skills شروع کنید. برای قواعد کامل کشف مهارت‌ها و وضعیت آزمایش‌ها، [PLATFORM-COMPATIBILITY.md](PLATFORM-COMPATIBILITY.md) را ببینید.

نسخه انگلیسی: [QUICKSTART.md](QUICKSTART.md).

## ۰. بررسی مخزن (اختیاری)

به Python نسخه ۳٫۹ یا بالاتر نیاز دارید. به بسته بیرونی نیازی نیست.

```bash
python tools/naab-skills.py validate
python tools/naab-skills.py doctor
```

دستور `validate` مهارت‌های اصلی در `.agents/skills/` را بررسی می‌کند. دستور `doctor` نشان می‌دهد کدام پوشه‌های نصب یا خروجی وجود دارند، آیا هر ۹ مهارت را دارند یا نه، و آیا نسخه موجودی با منبع اصلی تفاوت دارد یا نه (این تفاوت با کد خروج ۱ گزارش می‌شود؛ با `--force` تازه‌سازی کنید).

## ۱. پلتفرم‌هایی که `.agents/skills/` را مستقیم می‌خوانند

این پلتفرم‌ها به کپی نیاز ندارند: OpenAI Codex CLI، Google Antigravity، Gemini CLI، GitHub Copilot، Cursor، Windsurf، OpenCode، Roo Code و Freebuff Desktop. پوشه `.agents/skills/` را در مخزن خود نگه دارید و عامل را از همان مخزن اجرا کنید.

با یک درخواست روشن شروع کنید:

- «این کد ورود را برای تزریق SQL و هش ضعیف رمز بررسی کن.»
- «یک README با مراحل نصب و بخش عیب‌یابی بنویس.»
- «یک برنامه پروژه با نقاط عطف، ریسک‌ها و گزارش وضعیت هفتگی بساز.»

مسیریاب اول انگلیسی‌محور است و سیگنال‌های فارسی، ترکی، اسپانیایی، عربی و چینی هم دارد. اگر درخواست درست مسیریابی نشد، نام مهارت را در درخواست بنویسید (مثلاً «از naab-security استفاده کن»).

## ۲. نصب برای همه پروژه‌های این دستگاه

```bash
python tools/naab-skills.py install
```

این دستور مهارت‌ها را با همان بررسی پیش از کار، مرحله‌بندی و بازگردانی ایمن دستور `export` در `~/.agents/skills/` کپی می‌کند. برای مقصد دیگر از `--target <dir>` و برای جایگزینی نسخه‌های متفاوت از `--force` استفاده کنید. اگر `~/.agents` یک symlink باشد (در چیدمان‌های dotfiles رایج است)، دستور `install` عمداً متوقف می‌شود؛ در این حالت مسیر واقعی پوشه را با `--target` بدهید.

برای اطمینان از اینکه پوشه هر ۹ مهارت را دارد، `python tools/naab-skills.py doctor` را اجرا کنید؛ اگر نسخه‌ای تغییر کرده، ناقص باشد یا قابل بررسی نباشد، با کد ۱ خارج می‌شود.

## ۳. خروجی برای پلتفرم‌هایی که پوشه دیگری می‌خوانند

| پلتفرم | دستور |
|---|---|
| Claude Code | `python tools/naab-skills.py export --platform claude-code` |
| Cline | `python tools/naab-skills.py export --platform cline` |
| Continue | `python tools/naab-skills.py export --platform continue` |
| Claude.ai / Claude Desktop | `python tools/naab-skills.py export --platform claude-ai` |

دستور `claude-ai` برای هر مهارت یک فایل ZIP می‌سازد. در Claude.ai یا Claude Desktop برای هر مهارت یک ZIP بارگذاری کنید (آنجا فقط ZIP پشتیبانی می‌شود). برای ChatGPT از `python tools/naab-skills.py package --skill <name>` استفاده کنید؛ بارگذاری تک‌فایل `SKILL.md` در Freebuff و ChatGPT پشتیبانی می‌شود و هر فایل مهارت برای کارهای پایه به تنهایی کار می‌کند. جزئیات ایمنی در [EXPORT-AND-RELEASE.md](EXPORT-AND-RELEASE.md) است.

## ۴. بررسی کیفیت روی این دستگاه (برای مشارکت‌کنندگان)

```bash
python tests/validation/run_validation.py
python tools/naab-eval.py run --mode offline --baseline tests/eval/baselines/offline-v0.2.1.json --fail-on-regression
python tools/build_release.py --check-only
```

[CONTRIBUTING.md](../CONTRIBUTING.md)، [EVALUATION.md](EVALUATION.md) و [SKILL-ROUTING.md](SKILL-ROUTING.md) را ببینید. مستندات فنی به انگلیسی هستند.

## محدودیت‌های فعلی

- آزمایش اجرایی فقط برای Freebuff Desktop و OpenCode و Google Antigravity و یک نشست دستی Muse و به‌صورت جزئی انجام شده است (Muse اسکیل‌های مخزن را به‌صورت بومی کشف نمی‌کند). [tests/compatibility/runtime-results.md](../tests/compatibility/runtime-results.md) و [tests/compatibility/runtime-checklist.md](../tests/compatibility/runtime-checklist.md) را ببینید.
- بارگذاری دستی در این مخزن آزمایش نشده است.
- مسیریاب از سیگنال‌های کلیدواژه‌ای استفاده می‌کند. بازنویسی‌های تازه یا زبان‌های بدون سیگنال ممکن است اشتباه مسیریابی شوند؛ اگر مسیریابی مهم است نام مهارت را بنویسید.
