-- Above the Puddle: pure game model (no Defold APIs except math).
-- Four family members, four garments. Sort garments to wearers
-- (swaps free). Each garment may be CUT once only (1-3 units,
-- irreversible); the offcut becomes fabric. Sew fabric strips on
-- to lengthen a hem (+1 per tap, max +3 per garment). Win: every
-- wearer assigned a garment whose effective hem len-cut+sewn sits
-- inside their window [lo,hi] before the photo-bus timer ends.
--
-- Score and solver mirror tools/gen_levels.py exactly:
--   score = 500 + 50*min(fabric_left,4) - 25*alterations
--           + 200 if mission complete
--   alterations = cut garments + total sewn units
-- Solver: every assignment permutation, per pair every (cut,sewn)
-- landing in window, fabric constraint; best by (score, fewer
-- alterations, lexicographically smaller assign/cut/sewn).
local M = {}

M.NAMES = { "Aigerim", "Timur", "Dana", "Arman" }
M.MISSIONS = { "nocut", "fabric", "nosew", "fewalt", "exact", "smallcut" }

function M.fabric_left(def, cut, sewn)
  local f = def.fabric
  for i = 1, 4 do f = f + cut[i] - sewn[i] end
  return f
end

function M.alterations(cut, sewn)
  local a = 0
  for i = 1, 4 do
    if cut[i] > 0 then a = a + 1 end
    a = a + sewn[i]
  end
  return a
end

function M.eff_len(def, gi, cut, sewn)
  return def.garments[gi].len - cut[gi] + sewn[gi]
end

-- Returns ok, reason ("unassigned" / "toolong" / "tooshort" / "ready"),
-- plus first offending person index.
function M.evaluate(def, assign, cut, sewn)
  for gi = 1, 4 do
    if assign[gi] == 0 then return false, "unassigned", 0 end
  end
  for gi = 1, 4 do
    local pi = assign[gi]
    local eff = M.eff_len(def, gi, cut, sewn)
    if eff > def.persons[pi].hi then return false, "toolong", pi end
    if eff < def.persons[pi].lo then return false, "tooshort", pi end
  end
  return true, "ready", 0
end

function M.mission_ok(def, assign, cut, sewn)
  local kind, val = def.mission.kind, def.mission.value
  if kind == "nocut" then
    for i = 1, 4 do if cut[i] > 0 then return false end end
    return true
  elseif kind == "nosew" then
    for i = 1, 4 do if sewn[i] > 0 then return false end end
    return true
  elseif kind == "fabric" then
    return M.fabric_left(def, cut, sewn) >= val
  elseif kind == "fewalt" then
    return M.alterations(cut, sewn) <= val
  elseif kind == "smallcut" then
    local t = 0
    for i = 1, 4 do t = t + cut[i] end
    return t <= val
  elseif kind == "exact" then
    for gi = 1, 4 do
      local pi = assign[gi]
      if pi == 0 then return false end
      if M.eff_len(def, gi, cut, sewn) ~= def.persons[pi].lo then
        return false
      end
    end
    return true
  end
  return false
end

function M.mission_text(def)
  local kind, val = def.mission.kind, def.mission.value
  if kind == "nocut" then return "Mission: cut nothing" end
  if kind == "nosew" then return "Mission: sew nothing" end
  if kind == "fabric" then
    return "Mission: keep " .. val .. " fabric"
  end
  if kind == "fewalt" then
    return "Mission: at most " .. val .. " alterations"
  end
  if kind == "smallcut" then
    return "Mission: cut at most " .. val .. " total"
  end
  if kind == "exact" then return "Mission: every hem exact" end
  return ""
end

function M.score(def, assign, cut, sewn)
  local s = 500 + 50 * math.min(M.fabric_left(def, cut, sewn), 4)
    - 25 * M.alterations(cut, sewn)
  if M.mission_ok(def, assign, cut, sewn) then s = s + 200 end
  return s
end

function M.stars(def, cut, sewn)
  local a = M.alterations(cut, sewn)
  if a <= def.star3 then return 3 end
  if a <= def.star2 then return 2 end
  return 1
end

-- ------------------------------------------------------------ solver --

local function pair_options(def, gi, pi)
  local g, p = def.garments[gi], def.persons[pi]
  local out = {}
  for cut = 0, 3 do
    if g.len - cut >= 3 then
      for sewn = 0, 3 do
        local eff = g.len - cut + sewn
        if eff <= 14 and eff >= p.lo and eff <= p.hi then
          out[#out + 1] = { cut, sewn }
        end
      end
    end
  end
  return out
end

-- Best win (with mission when require_mission). Returns table with
-- assign/cut/sewn/score/alt/fabric_left/mission_ok, or nil.
function M.solve(def, require_mission)
  local best, best_key = nil, nil
  local perm = { 1, 2, 3, 4 }
  local function consider()
    local opts = {}
    for pi = 1, 4 do
      opts[pi] = pair_options(def, perm[pi], pi)
      if #opts[pi] == 0 then return end
    end
    for _, o1 in ipairs(opts[1]) do
    for _, o2 in ipairs(opts[2]) do
    for _, o3 in ipairs(opts[3]) do
    for _, o4 in ipairs(opts[4]) do
      local combo = { o1, o2, o3, o4 }
      local assign, cut, sewn = {}, {}, {}
      for pi = 1, 4 do
        local gi = perm[pi]
        assign[gi] = pi
        cut[gi] = combo[pi][1]
        sewn[gi] = combo[pi][2]
      end
      if M.fabric_left(def, cut, sewn) >= 0
          and (not require_mission
            or M.mission_ok(def, assign, cut, sewn)) then
        local sc = M.score(def, assign, cut, sewn)
        -- key mirrors Python: (score, -alt, -assign, -cut, -sewn)
        local key = { sc, -M.alterations(cut, sewn) }
        for i = 1, 4 do key[#key + 1] = -assign[i] end
        for i = 1, 4 do key[#key + 1] = -cut[i] end
        for i = 1, 4 do key[#key + 1] = -sewn[i] end
        local better = best_key == nil
        if not better then
          for i = 1, #key do
            if key[i] ~= best_key[i] then
              better = key[i] > best_key[i]
              break
            end
          end
        end
        if better then
          best_key = key
          best = { assign = assign, cut = cut, sewn = sewn, score = sc,
            alt = M.alterations(cut, sewn),
            fabric_left = M.fabric_left(def, cut, sewn),
            mission_ok = M.mission_ok(def, assign, cut, sewn) }
        end
      end
    end end end end
  end
  local function gen(k)
    if k == 4 then consider() return end
    for i = k, 4 do
      perm[k], perm[i] = perm[i], perm[k]
      gen(k + 1)
      perm[k], perm[i] = perm[i], perm[k]
    end
  end
  gen(1)
  return best
end

-- ------------------------------------------------------------ endless --
-- Mirrored exactly in tools/gen_levels.py (LCG 1664525/1013904223).

local function lcg(state)
  return (1664525 * state + 1013904223) % 4294967296
end

function M.endless_def(wave)
  local state = (987654321 + wave * 12345) % 4294967296
  local function rnd(n)
    state = lcg(state)
    return state % n
  end
  for _ = 1, 500 do
    local persons = {}
    for pi = 1, 4 do
      local lo = 6 + rnd(4)
      local width = 1 + rnd(2)
      persons[pi] = { name = M.NAMES[pi], lo = lo, hi = lo + width }
    end
    local garments, used = {}, {}
    for gi = 1, 4 do
      local t = 1 + rnd(8)
      while used[t] do t = 1 + rnd(8) end
      used[t] = true
      garments[gi] = { type = t, len = 5 + rnd(7) }
    end
    local fabric = rnd(4)
    local kind = M.MISSIONS[(wave - 1) % 6 + 1]
    local def = { title = "Endless Wave " .. wave,
      time = math.max(60, 130 - wave * 5), fabric = fabric,
      mission = { kind = kind, value = 0 },
      persons = persons, garments = garments, star2 = 0, star3 = 0 }
    local base = M.solve(def, false)
    if base then
      if kind == "fabric" then
        def.mission.value = base.fabric_left
      elseif kind == "fewalt" then
        def.mission.value = base.alt
      elseif kind == "smallcut" then
        local t = 0
        for i = 1, 4 do t = t + base.cut[i] end
        def.mission.value = t
      end
      local opt = M.solve(def, true)
      if opt and opt.alt >= 1 then
        def.star3 = opt.alt
        def.star2 = opt.alt + 2
        return def
      end
    end
  end
  return nil
end

return M
