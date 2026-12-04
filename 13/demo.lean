-- Week 13 Lean 4 Demo: Basic Logic & Equality Proofs

-- 1. Implication: P -> P
theorem imp_self (P : Prop) : P → P := by
  intro hp
  exact hp

-- 2. Conjunction commutativity: P ∧ Q -> Q ∧ P
theorem and_comm_demo (P Q : Prop) : P ∧ Q → Q ∧ P := by
  intro h
  cases h with
  | intro hp hq =>
    constructor
    · exact hq
    · exact hp

-- 3. Disjunction commutativity: P ∨ Q -> Q ∨ P
theorem or_comm_demo (P Q : Prop) : P ∨ Q → Q ∨ P := by
  intro h
  cases h with
  | inl hp => exact Or.inr hp
  | inr hq => exact Or.inl hq

-- 4. Natural number equality by reflexivity
theorem add_zero_demo (n : Nat) : n + 0 = n := by
  rfl
