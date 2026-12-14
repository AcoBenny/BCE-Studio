//! RACA v0.2: bounded derived policy and non-authoritative structural previews.
//! The existing Engine owns all proof, cache, storage and rule authority.
use super::{Engine, R, f, unfold};
use serde_json::{json, Value};
use std::collections::BTreeMap;

const WINDOW: usize = 64;
const KEY_BYTES: usize = 512;

#[derive(Default)]
struct Seen { count: usize, attempted: bool }

#[derive(Default)]
pub(super) struct Policy {
    pub(super) enabled: bool,
    seen: BTreeMap<String, Seen>,
    window: usize,
    misses: u64,
    allowed: u64,
    skipped: u64,
}
impl Policy {
    pub(super) fn reset(&mut self) {
        self.seen.clear();
        self.window = 0;
    }
    // A conservative proxy: cold work vs the existing exact-cache charge.
    // Count only eligible misses; never promise a future hit or wall-time saving.
    pub(super) fn observe(&mut self, key: &str, cold: usize, reuse: usize, build: usize) -> bool {
        self.misses = self.misses.saturating_add(1);
        if self.window == WINDOW { self.reset(); }
        self.window += 1;
        let saving = cold.saturating_sub(reuse.saturating_add(1));
        let mut allow = false;
        if key.len() <= KEY_BYTES && saving > 0 {
            let item = self.seen.entry(key.to_owned()).or_default();
            item.count += 1;
            let threshold = 2usize.max(1usize.saturating_add(build.div_ceil(saving)));
            if !item.attempted && item.count >= threshold {
                item.attempted = true;
                allow = true;
            }
        }
        if allow { self.allowed = self.allowed.saturating_add(1); }
        else { self.skipped = self.skipped.saturating_add(1); }
        allow
    }
    pub(super) fn metrics(&self) -> Value {
        json!({"enabled":self.enabled,"eligible_misses":self.misses,
            "admission_attempts":self.allowed,"skipped":self.skipped,
            "window_entries":self.seen.len(),"window_observations":self.window,
            "max_window":WINDOW,"key_bytes_cap":KEY_BYTES})
    }
}
impl Engine {
    pub fn raca_policy(&mut self, enabled: bool) -> R<Value> {
        self.fresh()?;
        if enabled != self.raca.enabled {
            self.cache.clear();
            self.cache_bytes = 0;
            self.raca = Policy { enabled, ..Policy::default() };
        }
        self.metrics()
    }
    /// REFINE: compare two active, typed, same-predicate fact cells.
    /// No inferred membership, new predicate, negation, or canonical mutation.
    pub fn raca_refine(&self, left: &str, right: &str) -> R<Value> {
        self.fresh()?;
        if left == right { return Err("distinct observations required".into()); }
        let a = self.ix.cells.get(left).ok_or("inactive or unknown left")?;
        let b = self.ix.cells.get(right).ok_or("inactive or unknown right")?;
        if a["kind"] != "fact" || b["kind"] != "fact" {
            return Err("REFINE supports fact observations only".into());
        }
        let x = a["atom"].as_array().ok_or("left atom")?;
        let y = b["atom"].as_array().ok_or("right atom")?;
        if x.is_empty() || x.len() != y.len() || x[0] != y[0] {
            return Err("incompatible observation types or predicates".into());
        }
        let mut common = Vec::new();
        let mut differences = Vec::new();
        for i in 1..x.len() {
            if x[i] == y[i] { common.push(json!({"position":i,"value":x[i]})); }
            else { differences.push(json!({"position":i,"left":x[i],"right":y[i]})); }
        }
        let result = json!({"status":"PROVISIONAL","authority":false,"predicate":x[0],
            "sources":[left,right],"common":common,"differences":differences,
            "scope":"observed-facts-only","learned":null});
        self.fresh()?;
        Ok(result)
    }
    /// FOLD: exact existing unfolding operation, preview only. Never adds a rule.
    pub fn raca_fold(&self, outer: &str, inner: &str, at: usize) -> R<Value> {
        self.fresh()?;
        if outer == inner { return Err("distinct rule dependencies required".into()); }
        let a = self.ix.cells.get(outer).ok_or("inactive or unknown outer")?;
        let b = self.ix.cells.get(inner).ok_or("inactive or unknown inner")?;
        if a["kind"] != "rule" || b["kind"] != "rule" {
            return Err("FOLD supports plain rules only".into());
        }
        let expanded = unfold(outer, a, inner, b, at)?;
        let mut rule = expanded.clone();
        let object = rule.as_object_mut().ok_or("rule")?;
        object.remove("deps"); object.remove("at");
        object.insert("kind".into(), json!("rule"));
        let id = f::validate_cell(&self.schema, &rule).map_err(|e| e.to_string())?;
        let result = json!({"status":"PROVISIONAL","authority":false,"candidate":rule,
            "candidate_id":id,"dependencies":[outer,inner],"at":at,"learned":null,
            "scope":"structural-preview-not-admitted"});
        self.fresh()?;
        Ok(result)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn repeated_cost_positive_only() {
        let mut p=Policy::default();
        assert!(!p.observe("a",30,10,12));
        assert!(p.observe("a",30,10,12));
        assert!(!p.observe("a",30,10,12));
        assert_eq!(p.allowed,1);
    }
    #[test] fn never_promote_unprofitable() {
        let mut p=Policy::default();
        for _ in 0..200 { assert!(!p.observe("a",10,10,1)); }
        assert_eq!(p.allowed,0);
    }
    #[test] fn bounded_and_reset() {
        let mut p=Policy::default();
        for i in 0..200 { assert!(!p.observe(&format!("{i}"),100,2,2)); }
        assert!(p.seen.len()<=WINDOW);
        assert!(p.window<=WINDOW);
        p.reset();
        assert!(p.seen.is_empty());
        assert_eq!(p.window,0);
        assert!(!p.observe(&"a".repeat(KEY_BYTES+1),100,1,1));
        assert!(p.seen.is_empty());
    }
}
