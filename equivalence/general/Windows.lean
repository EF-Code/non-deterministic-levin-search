import Std

namespace Windows

-- Starts are stored in reverse parent order, so the head is the latest
-- median and the tail contains exactly its predecessors.
def below (u : Nat) (zs : List Nat) := zs.countP (fun z => decide (z < u))

def Sparse (gap R : Nat) : List Nat → Prop
  | [] => True
  | z :: zs => below (z+gap) zs < R ∧ Sparse gap R zs

theorem below_mono (xs : List Nat) {u v : Nat} (h : u ≤ v) :
    below u xs ≤ below v xs := by
  unfold below
  induction xs with
  | nil => simp
  | cons x xs ih =>
    simp only [List.countP_cons, decide_eq_true_eq]
    split <;> split <;> omega

-- Any interval of width gap contains at most R entries, counting ties.
theorem next_band (zs : List Nat) (gap R u : Nat) (valid : Sparse gap R zs) :
    below (u+gap) zs ≤ below u zs + R := by
  induction zs with
  | nil => simp [below]
  | cons z zs ih =>
    rw [Sparse] at valid
    by_cases h : u ≤ z
    · have cmp := below_mono zs (Nat.add_le_add_right h gap)
      have small := valid.1
      unfold below at *
      simp only [List.countP_cons, decide_eq_true_eq]
      split <;> split <;> omega
    · have prev := ih valid.2
      unfold below at *
      simp only [List.countP_cons, decide_eq_true_eq]
      split <;> split <;> omega

theorem layers (zs : List Nat) (gap R u q : Nat) (valid : Sparse gap R zs)
    (first : below (u+gap) zs ≤ R) :
    below (u+gap*(q+1)) zs ≤ R*(q+1) := by
  induction q with
  | zero => simpa
  | succ q ih =>
    have step := next_band zs gap R (u+gap*(q+1)) valid
    rw [Nat.mul_succ gap (q+1), ← Nat.add_assoc, Nat.mul_succ R (q+1)]
    omega

theorem median_packing (z : Nat) (zs : List Nat) (w gap R : Nat)
    (pos : 0 < gap) (valid : Sparse gap R (z::zs))
    (span : ∀ t ∈ zs, t ≤ z+w) :
    (z::zs).length ≤ R*(w/gap+1) := by
  have first : below (z+gap) (z::zs) ≤ R := by
    have lim := (Sparse.eq_2 gap R z zs ▸ valid).1
    unfold below at *
    simp only [List.countP_cons, decide_eq_true_eq]
    split <;> omega
  have packed := layers (z::zs) gap R z (w/gap) valid first
  have limit : w < gap*(w/gap+1) := by
    have := Nat.div_add_mod w gap
    have := Nat.mod_lt w pos
    rw [Nat.mul_succ]
    omega
  have all : below (z+gap*(w/gap+1)) (z::zs) = (z::zs).length := by
    apply List.countP_eq_length.mpr
    intro x hx
    simp only [decide_eq_true_eq]
    rcases List.mem_cons.mp hx with rfl | h
    · omega
    · have := span x h
      omega
  rw [all] at packed
  exact packed

#print axioms median_packing
end Windows

namespace Windows

def mulAll : List Nat → Nat
  | [] => 1
  | x::xs => x * mulAll xs

def Split (xs : List Nat) (y : Nat) (ys : List Nat) : Prop :=
  xs.length = ys.length+1 ∧ xs.sum = y+ys.sum ∧ mulAll xs = y*mulAll ys

theorem promote {xs ys : List Nat} {y : Nat} (x : Nat) (s : Split xs y ys) :
    Split (x::xs) y (x::ys) := by
  obtain ⟨hl,hs,hp⟩ := s
  simp only [Split, List.length_cons, List.sum_cons, mulAll, hl, hs, hp]
  exact ⟨trivial, by omega, by rw [Nat.mul_left_comm]⟩

theorem extract (xs : List Nat) (a : Nat) (low : Bool)
    (off : if low then xs.sum < xs.length*a else xs.length*a < xs.sum) :
    ∃ y ys, Split xs y ys ∧ (if low then y < a else a < y) := by
  induction xs with
  | nil => simp at off
  | cons x xs ih =>
    by_cases hx : (if low then x < a else a < x)
    · exact ⟨x,xs,⟨rfl,rfl,rfl⟩,hx⟩
    · simp only [List.sum_cons,List.length_cons,Nat.succ_mul] at off
      obtain ⟨y,ys,s,h⟩ := ih (by cases low <;> simp at * <;> omega)
      exact ⟨y,x::ys,promote x s,h⟩

theorem smooth (x a y : Nat) (lo : x ≤ a) (hi : a ≤ y) :
    x*y ≤ a*(x+y-a) := by
  have h := Nat.mul_le_mul_left (y-a) lo
  rw [Nat.mul_comm (y-a) x, Nat.mul_comm (y-a) a] at h
  calc
    x*y = a*x + x*(y-a) := by
      conv => lhs; rhs; rw [← Nat.add_sub_of_le hi]
      rw [Nat.mul_add,Nat.mul_comm x a]
    _ ≤ a*x + a*(y-a) := Nat.add_le_add_left h _
    _ = a*(x+y-a) := by rw [← Nat.mul_add,show x+(y-a)=x+y-a by omega]

-- Discrete product bound via replacing a low and a high entry by
-- the integer mean bound a and their remaining sum.
theorem boxes (a n : Nat) (xs : List Nat) (len : xs.length = n)
    (budget : xs.sum ≤ n*a) : mulAll xs ≤ a^n := by
  induction n generalizing xs with
  | zero =>
    cases xs <;> simp_all [mulAll]
  | succ n ih =>
    cases xs with
    | nil => simp at len
    | cons x xs =>
      simp only [List.length_cons,Nat.succ.injEq] at len
      rw [List.sum_cons,Nat.succ_mul] at budget
      rw [mulAll,Nat.pow_succ,Nat.mul_comm (a^n)]
      by_cases ok : x ≤ a ∧ xs.sum ≤ n*a
      · exact Nat.mul_le_mul ok.1 (ih xs len ok.2)
      obtain ⟨y,ys,⟨hl,hs,hp⟩,hy⟩ := extract xs a (decide (a < x)) (by
        split <;> simp_all <;> omega)
      have sm : x*y ≤ a*(x+y-a) := by
        split at hy
        · rw [Nat.mul_comm x y,Nat.add_comm x y]
          exact smooth y a x (by omega) (by simp_all; omega)
        · exact smooth x a y (by simp_all) (by omega)
      have step := ih ((x+y-a)::ys) (by simp; omega)
        (by rw [List.sum_cons]; split at hy <;> simp_all <;> omega)
      rw [hp,← Nat.mul_assoc]
      apply Nat.le_trans (Nat.mul_le_mul_right _ sm)
      rw [Nat.mul_assoc]
      exact Nat.mul_le_mul_left _ step

#print axioms boxes
end Windows
