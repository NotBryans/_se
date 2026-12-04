# 第13週習題：用 AI 與 minilib 學習 Lean 4 數學證明

本週透過 AI 協作並參考 `lean-minilib` 與《Logic》教材，學習 **Lean 4 定理證明器 (Theorem Prover)** 的核心概念與邏輯證明方式。

---

## 1. 我看懂了 Lean 在證明什麼？

在傳統數學中，我們用紙筆寫下推導步驟，再由人類（老師或同儕）檢查有沒有邏輯漏洞；而在 **Lean 4** 裡，**寫數學證明其實就是在寫程式**。

### 核心概念：Curry–Howard 對應 (Propositions as Types, Proofs as Programs)
- **命題 (Proposition) = 型別 (Type)**：例如一個數學定理 `P -> Q`（若 P 則 Q），在 Lean 裡就是一個「輸入型別為 `P`、輸出型別為 `Q` 的函式型別」。
- **證明 (Proof) = 程式 / 值 (Term / Program)**：只要你能寫出一個符合該型別的函式或值，就等於你構造出了該命題的證明。
- **Tactics（策略模式 `by ...`）**：Lean 提供像 `intro`、`exact`、`constructor`、`cases`、`rw`、`rfl` 等指令，讓我們一步一步拆解目標（Goal），就像在解謎一樣把所有子目標消滅。

### 具體看懂的基礎證明範例（對應 `demo.lean`）
1. **蘊含 (Implication)**：`theorem imp_self (P : Prop) : P -> P`
   - 使用 `intro hp` 假設我們已經有 `P` 的證明 `hp`，再用 `exact hp` 直接交出 `P`，證明結束。
2. **且的交換律 (And Commutativity)**：`theorem and_comm_demo (P Q : Prop) : P ∧ Q -> Q ∧ P`
   - 用 `intro h` 拿到 `P ∧ Q`，用 `cases h with | intro hp hq =>` 拆成 `hp : P` 與 `hq : Q`，最後用 `constructor` 分別填入 `exact hq` 與 `exact hp`。
3. **等式與歸納法 (Equality & Induction)**：`theorem add_zero_demo (n : Nat) : n + 0 = n`
   - 直接用 `rfl`（反身性 Reflexivity），因為在自然數的定義中 `n + 0` 化簡後就完全等於 `n`。

---

## 2. 為何那樣就算「證明完畢」？

剛開始看 Lean 時會覺得很神奇：為什麼打了幾行 `intro`、`exact`、`rfl`，最後沒有紅線、顯示 `No goals` 就算數學上**嚴格證明完畢**？原因有三層保障：

1. **所有待證目標歸零 (`No goals`) 且沒有 `sorry`**
   - 每個 tactic 都是嚴格的邏輯推論規則，把原本的目標（Goal）轉換成更小的子目標。當所有子目標都被成功匹配並消除，且程式中沒有使用作弊用的佔位符 `sorry` 時，代表推導鏈完全閉合，沒有跳步或漏掉邊界情況（例如歸納法一定會強制要求證明 Base Case 和 Inductive Step）。
2. **型別檢查即邏輯驗證 (Type Checking = Proof Verification)**
   - 根據 Curry–Howard 對應，如果一個命題 `P` 是假的（例如 `False`），在 Lean 的型別系統中**不可能**構造出任何屬於型別 `P` 的值。因此，只要你寫出的證明程式通過型別檢查，就從數學上保證了該命題必然為真。
3. **極小化核心驗證器 (Trusted Kernel)**
   - 不論我們用了多複雜的 Tactics 或 AI 幫忙寫證明，最後都會被編譯成最底層的 **Proof Term（證明項）**，交給 Lean 體積非常小、經過嚴格審查的核心（Kernel）做型別檢查。只要 Kernel 通過，就代表這份證明 **100% 符合形式邏輯公理，不存在任何人類肉眼可能忽略的漏洞**。

---

## 3. 本資料夾檔案
- `README.md`：本週學習心得與 Lean 證明原理解析
- `demo.lean`：基礎命題邏輯與自然數等式的 Lean 4 證明範例

## 4. AI 協作說明
本週學習筆記與 `demo.lean` 範例透過與 Google Gemini 協作完成。
