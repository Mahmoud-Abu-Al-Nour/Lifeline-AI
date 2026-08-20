import asyncio
from playwright.async_api import async_playwright

async def run_test():
    results = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--ignore-certificate-errors'])
        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()
        
        errors = []
        page.on("pageerror", lambda err: errors.append(err))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        
        async def run_query(test_name, query, expected_video_id, expected_title, lang='en', expect_video=True):
            print(f"\\n==========================\\nRunning {test_name}\\n==========================")
            await page.goto("http://localhost:4200")
            await page.wait_for_selector(".chat-input")
            
            if lang == 'ar':
                await page.click("button:has-text('العربية')")
                await page.wait_for_timeout(500)
            else:
                await page.click("button:has-text('English')")
                await page.wait_for_timeout(500)
                
            await page.fill(".chat-input", query)
            await page.click(".send-btn")
            
            try:
                await page.wait_for_selector(".bubble-assistant:last-child", timeout=15000)
                await page.wait_for_timeout(2000)
            except Exception as e:
                results.append(f"{test_name}\\tResponse\\tFailed\\tFAIL")
                return
            
            if not expect_video:
                # verify iframe is NOT present
                frames = await page.locator("iframe").count()
                if frames == 0:
                    results.append(f"{test_name}\\tVideo Hidden\\tHidden\\tPASS")
                else:
                    results.append(f"{test_name}\\tVideo Hidden\\tFound {frames} frames\\tFAIL")
                return

            try:
                await page.wait_for_selector(f"text={expected_title}", timeout=5000)
                results.append(f"{test_name}\\tTitle Match\\tFound\\tPASS")
            except:
                results.append(f"{test_name}\\tTitle Match\\tNot Found\\tFAIL")
            
            expected_src = f"https://www.youtube.com/embed/{expected_video_id}"
            try:
                iframe = await page.wait_for_selector(f"iframe[src='{expected_src}']", timeout=5000)
                results.append(f"{test_name}\\tIframe URL\\tMatched\\tPASS")
            except:
                results.append(f"{test_name}\\tIframe URL\\tNot Found\\tFAIL")
                return

        await run_query("Choking (EN)", "Someone is choking", "GymXjJJ7Ugo", "Children First Aid: Choking Child part 1")
        await run_query("Burns (EN)", "How do I treat a burn injury?", "", "", expect_video=False)
        
        await browser.close()
        
        print("\\n==================================================")
        print("FINAL OUTPUT")
        print("==================================================")
        print("Test\\tExpected\\tActual\\tStatus")
        for r in results:
            print(r)

asyncio.run(run_test())
