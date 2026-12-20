//! Sparse co-change support aggregation in first-observation order.

use std::collections::{hash_map::Entry, HashMap};
use std::{mem, ptr, slice};

const MAX_EVENT_KEYS: usize = 100;

#[repr(C)]
#[derive(Debug, PartialEq, Eq)]
pub struct PairCount {
    pub left: u32,
    pub right: u32,
    pub support: u64,
}

#[repr(C)]
pub struct PairBuffer {
    pub items: *mut PairCount,
    pub len: usize,
}

fn count_pairs(keys: &[u32], offsets: &[usize], kinds: &[u8]) -> Option<Vec<PairCount>> {
    if offsets.first() != Some(&0)
        || offsets.last() != Some(&keys.len())
        || kinds.iter().any(|&kind| kind > 1)
        || keys.iter().any(|&key| key as usize >= kinds.len())
    {
        return None;
    }
    let mut positions: HashMap<(u32, u32), usize> = HashMap::new();
    let mut counts: Vec<PairCount> = Vec::new();
    for boundary in offsets.windows(2) {
        let event = keys.get(boundary[0]..boundary[1])?;
        if event.len() > MAX_EVENT_KEYS {
            return None;
        }
        for (index, &left) in event.iter().enumerate() {
            for &right in &event[index + 1..] {
                if kinds[left as usize] != kinds[right as usize] {
                    continue;
                }
                match positions.entry((left, right)) {
                    Entry::Occupied(entry) => {
                        let count = &mut counts[*entry.get()];
                        count.support = count.support.checked_add(1)?;
                    }
                    Entry::Vacant(entry) => {
                        entry.insert(counts.len());
                        counts.push(PairCount {
                            left,
                            right,
                            support: 1,
                        });
                    }
                }
            }
        }
    }
    Some(counts)
}

#[no_mangle]
pub extern "C" fn refactor_kernel_abi_version_v1() -> u32 {
    1
}

unsafe fn input_slice<'a, T>(data: *const T, len: usize) -> Option<&'a [T]> {
    if len == 0 {
        return Some(&[]);
    }
    if data.is_null() || len > isize::MAX as usize / mem::size_of::<T>() {
        return None;
    }
    Some(unsafe { slice::from_raw_parts(data, len) })
}

/// # Safety
/// Non-empty input buffers must point to `len` initialized elements and remain
/// valid for the duration of this call. `output` must be writable and unique.
#[no_mangle]
pub unsafe extern "C" fn refactor_count_pairs_v1(
    keys: *const u32,
    keys_len: usize,
    offsets: *const usize,
    offsets_len: usize,
    kinds: *const u8,
    kinds_len: usize,
    output: *mut PairBuffer,
) -> i32 {
    let Some(output) = (unsafe { output.as_mut() }) else {
        return 1;
    };
    *output = PairBuffer {
        items: ptr::null_mut(),
        len: 0,
    };
    let inputs = unsafe {
        (
            input_slice(keys, keys_len),
            input_slice(offsets, offsets_len),
            input_slice(kinds, kinds_len),
        )
    };
    let (Some(keys), Some(offsets), Some(kinds)) = inputs else {
        return 1;
    };
    let Some(counts) = count_pairs(keys, offsets, kinds) else {
        return 1;
    };
    if !counts.is_empty() {
        let items = counts.into_boxed_slice();
        output.len = items.len();
        output.items = Box::into_raw(items) as *mut PairCount;
    }
    0
}

/// # Safety
/// Release a non-empty result from `refactor_count_pairs_v1` exactly once,
/// using its original pointer and length. Null with length zero is allowed.
#[no_mangle]
pub unsafe extern "C" fn refactor_free_pairs_v1(items: *mut PairCount, len: usize) {
    if !items.is_null() && len != 0 {
        drop(unsafe { Box::from_raw(ptr::slice_from_raw_parts_mut(items, len)) });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserves_order_and_duplicate_support() {
        let rows = count_pairs(&[2, 0, 0, 1, 2, 0], &[0, 4, 6], &[0, 1, 0]).unwrap();
        assert_eq!(
            rows,
            vec![
                PairCount {
                    left: 2,
                    right: 0,
                    support: 3
                },
                PairCount {
                    left: 0,
                    right: 0,
                    support: 1
                },
            ]
        );
    }

    #[test]
    fn refuses_invalid_shape_and_group() {
        assert!(count_pairs(&[0], &[1, 1], &[0]).is_none());
        assert!(count_pairs(&[1], &[0, 1], &[0]).is_none());
        assert!(count_pairs(&[0; 101], &[0, 101], &[0]).is_none());
        assert_eq!(count_pairs(&[], &[0], &[]).unwrap(), Vec::new());
    }
}
