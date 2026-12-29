# my-Patches (Simon Patches 0.1.0)

個人 Morphe patch bundle；不是原作者的正式發行版。本專案只產生補丁，不包含原廠或修改後的 APK，不需要登入 Apple、Google 或 Instagram。

## 目標（2026-12-29 可查到的最新穩定版）

| App | Package | Version | Build |
|---|---|---|---|
| Apple Music | com.apple.android.music | 7.1.0 | 1635 |
| Instagram | com.instagram.android | 460.0.0.45.74 | arm64 386614099 |

Apple Music：只包含 Samsung Modes and Routines support，可從三星「播放音樂」選 Apple Music；使用 Nich87 v1.14.0 中已存在的 receiver 與 manifest patch，獨立出最小 MPE，預設開啟。其他 Apple Music 補丁完全不加入。

Instagram：採用 HushGram v0.0.27 全部 217 個補丁（包括 Hide ads、Download any story、Download any reel 等），保留上游相容性、預設值及繁體中文設定。若想只使用部分功能，在 Morphe Manager 的 Settings → Patching → Expert mode 選擇。HushGram 自己的設定也能按功能調整。不包含 Google Maps。

Morphe Manager 建議 2.12.0 以上。App 版號以當日公開的正式發布資料和上游支援清單交叉核對，Google Play 區域分批更新可能不同。

## 手機快速加入（v0.1.0 初版測試）

已發行經 GitHub Actions 編譯及檢查的 [v0.1.0](https://github.com/xangin/my-Patches/releases/tag/v0.1.0)。在 Morphe Manager → Sources → + → Remote 貼入：

```
https://github.com/xangin/my-Patches
```

也可用 [在 Morphe 開啟來源](https://morphe.software/add-source?github=xangin/my-Patches)，或下載 [simon-patches-0.1.0.mpp](https://github.com/xangin/my-Patches/releases/download/v0.1.0/simon-patches-0.1.0.mpp) 後由 Local 匯入。

本初版沒有補丁包簽章，已通過編譯、目錄、DEX 與 SHA-256 驗證，但尚未測試手機 APK 修補、安裝與實際操作。請先測試再作日常使用。

## 編譯（macOS/Linux）

需要 Git、Python 3.9+、JDK 21、Android SDK（platforms;android-37.0、build-tools;37.0.0）及網路。先確認：

```bash
java -version
python3 --version
echo "$ANDROID_HOME"
```

在此目錄執行：

```bash
python3 build.py
```

預設輸出 dist/simon-patches-0.1.0.mpp，同時輸出 catalog、SHA-256 和授權聲明。腳本以獨立目錄下載指定 HushGram commit，套用 overlay，重建 catalog，再編譯及檢查 DEX、218 個補丁、相容版本、檔案雜湊。失敗直接停止，不產生已驗證輸出。若要先檢閱完整原始碼：

```bash
python3 build.py --prepare-only
```

每次工作使用新目錄，不會刪除既有檔案、APK、keystore 或覆蓋 dist。若 dist 已存在，用 --output dist-next。完整對應來源留在終端顯示的 source 目錄。

## GitHub Actions

推送至 main 後自動編譯，也可在 [Actions → Build Simon Patches](https://github.com/xangin/my-Patches/actions) 手動執行。編譯與驗證成功才上傳 simon-patches artifact；獨立的發行 workflow 從成功的 main 分支編譯取得已驗證檔案，發布 v0.1.0 測試版及 Morphe 使用的 patches-bundle.json。不需要 PAT。不覆寫同版已發行檔；後續版本需調整版本與發行流程，並重新驗證相容性。不要用上游簽章或上游更新 URL 發布修改版。

## 手機安裝和驗收

1. Morphe Manager → Sources → + → Remote，加入本 repo；或由 Local 匯入 MPP。設定 Expert mode 檢查 App 和補丁清單。
2. 使用從可信任來源取得的原版 APK/APKM，核對 package、versionName/versionCode 及原始簽章。不要從來路不明的網站下載帶修改的 APK。
3. 選 Apple Music 7.1.0，清單應僅顯示 Samsung Modes and Routines support。
4. Patch 後以現有 Morphe APK 簽章安裝；如原 App 使用不同簽章，Android 不能直接覆蓋，先備份及確認帳號復原方式。保留現有 Morphe keystore。
5. 在 Apple Music 先播過歌曲使佇列存在，再在三星模式與日常行程的「播放音樂」選 Apple Music。測試暫停後觸發、已播放時重複觸發、重新開機再測試。
6. 選 Instagram 460.0.0.45.74，確認版本/arm64 build。啟用 Hide ads、Download any story。測試登入、首頁/限時動態/Reels 廣告過濾、下載自己或獲授權的限動、DM、發文、繁中設定。先用非主要帳戶測試，修改版仍可能觸發平台風控。

## 安全和版號

- 只採用已公開的 GPL-3.0 上游源碼，pin 具體 release commit；保留上游授權與署名。
- 不修改 DRM、訂閱、帳號驗證；不加入額外 Apple Music 權限或網路功能。MEDIA_BUTTON receiver 是 exported 的，符合 Samsung Routines 發現需求，也表示其他應用可能送出媒體鍵指令。
- 不會自動下載、修改或安裝 APK；用戶自行控制。
- 不聲稱修改版一定安全，或能保證 Meta 不限制重新簽章的 APK。
- 日後 App 新版需重新核對 APK 與 patch 相容，不盲目放寬版本。HushGram 版本更新也要審核 overlay 修改位置、依賴圖和實機結果，再更新鎖定 commit 及版本表。

## 上游與授權

- HushGram：https://github.com/SysAdminDoc/HushGram/tree/v0.0.27（GPL-3.0，保留 NOTICE 內的 Section 7 署名及其他要求）
- Nich87： https://github.com/Nich87/nich87-patches/tree/v1.14.0（GPL-3.0，授權附於 licenses）
- Morphe： https://github.com/MorpheApp/morphe-patcher

上游來源的 NOTICE、LICENSE、版權標頭不得移除。公開分享編譯版時，提供完整相應源碼及授權。本 overlay 的衍生修改依 GPL-3.0 授權。

## 本次驗證狀態

- [GitHub Actions 編譯成功](https://github.com/xangin/my-Patches/actions/runs/52470927162)：218 個補丁的 catalog、相容版本、DEX、bundle index、SHA-256 與上游打包驗證通過。
- [發行及來源索引建立成功](https://github.com/xangin/my-Patches/actions/runs/52471533796)：v0.1.0 測試版及 patches-bundle.json 已發布。
- 尚未在手機上驗證實際 APK patch、安裝、三星 Modes and Routines 或 Instagram 功能，不保證全部功能正常。
