import type { Constraint } from "./types";
const names: Record<string, string> = {
  machine_a: "Extruder A",
  machine_b: "Packaging B",
  machine_c: "Thermal curing C",
  compressor: "Air compressor",
  chiller: "Chiller",
  pump: "Water pump",
};
export function ruleTitle(c: Constraint) {
  const p = c.params,
    a = names[c.asset_id] || c.asset_id;
  switch (c.constraint_type) {
    case "min_continuous_run":
      return `${a}: continuous operation`;
    case "precedence":
      return `${names[String(p.after_asset_id)] || p.after_asset_id} after ${names[String(p.before_asset_id)] || p.before_asset_id}`;
    case "co_requirement":
      return `${names[String(p.required_asset_id)] || p.required_asset_id} support for ${names[String(p.trigger_asset_id)] || p.trigger_asset_id}`;
    case "maintenance_window":
      return `${a}: maintenance lockout`;
    case "max_power_budget":
      return "Site power ceiling";
    case "mutual_exclusion":
      return "Separate equipment operation";
    case "required_runtime":
      return `${a}: required runtime`;
    default:
      return "Operating guidance needs clarification";
  }
}
export function ruleDescription(c: Constraint) {
  const p = c.params;
  switch (c.constraint_type) {
    case "min_continuous_run":
      return `Run for at least ${p.min_slots} consecutive ${Number(p.min_slots) === 1 ? "hour" : "hours"} after each start.`;
    case "precedence":
      return `Complete all ${names[String(p.before_asset_id)] || p.before_asset_id} batches before the next process starts${Number(p.gap_slots) ? `, with ${p.gap_slots} hours between them.` : "."}`;
    case "co_requirement":
      return `Keep ${names[String(p.required_asset_id)] || p.required_asset_id} on whenever ${names[String(p.trigger_asset_id)] || p.trigger_asset_id} runs${Number(p.cooldown_slots) ? `, plus ${p.cooldown_slots} ${Number(p.cooldown_slots) === 1 ? "hour" : "hours"} of cooldown.` : "."}`;
    case "maintenance_window":
      return `Keep this machine off from ${Number(p.start_slot) + 8}:00 to ${Number(p.end_slot) + 8}:00.`;
    case "max_power_budget":
      return `Keep total grid demand at or below ${p.max_kw} kW.`;
    case "required_runtime":
      return `Complete ${p.required_slots} operating hours in the shift.`;
    case "mutual_exclusion":
      return "These two assets cannot run in the same time slot.";
    default:
      return "This statement cannot be translated into an executable rule without clarification.";
  }
}
