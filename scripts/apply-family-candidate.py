"""Experimental family rules. Compile success does not imply safe gameplay."""
from pathlib import Path
import sys

core = Path(sys.argv[1]) / "Source"

def edit(name, transform):
    path = core / name
    old = path.read_text()
    new = transform(old)
    if old == new:
        raise RuntimeError(f"No changes in {name}")
    path.write_text(new)

def once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"Expected one match: {old[:100]}")
    return text.replace(old, new, 1)

def body(text, signature, replacement, prepend=False):
    i = text.index(signature)
    if text.count(signature) != 1:
        raise RuntimeError("Ambiguous signature: " + signature)
    a = text.index("{", i)
    if prepend:
        return text[:a+1] + "\n" + replacement + "\n" + text[a+1:]
    depth = 1
    b = a+1
    while depth and b < len(text):
        depth += (text[b] == "{") - (text[b] == "}")
        b += 1
    if depth:
        raise RuntimeError("Unbalanced body: " + signature)
    return text[:a+1] + "\n" + replacement + "\n}" + text[b:]

def pedestrian(text):
    marker = "MATCH_FUNC(0x45ce50)\nvoid Ped::TakeDamage(s16 damage)"
    text = once(text, marker, """// Conservative experimental protection; mission actors need explicit classification.
static bool ClausopolisProtected(Ped& ped)
{
    const s32 occupation = ped.get_occupation_403980();
    return !ped.PedTypeIs_45EDE0(ped_type::player_2) &&
        occupation != ped_ocupation_enum::armed_gang_member_19 &&
        occupation != ped_ocupation_enum::gang_driver_42 &&
        occupation != ped_ocupation_enum::criminal &&
        occupation != ped_ocupation_enum::criminal_type_1 &&
        occupation != ped_ocupation_enum::criminal_type_2;
}

""" + marker)
    text = body(text, "void Ped::TakeDamage(s16 damage)", "    if (ClausopolisProtected(*this)) return;", True)
    text = body(text, "char_type Ped::HandlePedHitByObject_45D000(Object_2C* pTargetPed)", "    if (ClausopolisProtected(*this)) return false;", True)
    return body(text, "void Ped::Kill_46F9D0()", "    if (ClausopolisProtected(*this)) { set_health_4039A0(100); return; }", True)

def collision(text):
    return body(text, "void Char_B4::HandleCarImpact_5538A0(Car_BC* pCar, u8 bUnknown, Fix16 x, Fix16 y)", """    if (!field_7C_pPed || field_7C_pPed->GetPedState_403990() == ped_state_1::dead_9 ||
        field_7C_pPed->GetPedState_403990() == ped_state_1::immobilized_8 ||
        field_C_ped_state_2 == ped_state_2::lying_on_floor_22) return;
    Fix16_Point direction(x, y);
    HandleGenericImpact_553E00(direction.atan2_40F790(), dword_6FD9B0, kFP16Zero_6FD9E4, 0);""")

def particles(text):
    for sig in ("void Particle_8::EmitBloodBurst_53E450(Fix16 x, Fix16 y, Fix16 z, Ang16 ang)",
                "void Particle_8::SpawnBlood_53E880(Fix16 xpos, Fix16 ypos, Fix16 zpos)"):
        text = body(text, sig, "    return;")
    return text

def crowds(text):
    return once(text,
        "if ((u8)field_6_num_peds_on_screen < (u16)pZoneInfo->field_A_ped_density / 25)",
        """const s32 original_target = (u16)pZoneInfo->field_A_ped_density / 25;
            const s32 boosted_target = original_target + original_target / 2;
            const s32 crowd_target = original_target >= 36 ? original_target :
                (boosted_target > 36 ? 36 : boosted_target);
            if ((u8)field_6_num_peds_on_screen < crowd_target)""")

edit("Char_Pool.cpp", crowds)
edit("Ped.cpp", pedestrian)
edit("char.cpp", collision)
edit("Particle_8.cpp", particles)
print("Candidate transformations applied; runtime validation required.")
