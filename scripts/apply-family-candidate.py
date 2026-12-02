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
static bool ClausopolisProtected(const Ped& ped)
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
    text = body(text, "bool Ped::HandlePedHitByObject_45D000(Object* pObj)", "    if (ClausopolisProtected(*this)) return false;", True)
    return body(text, "void Ped::Kill_46F9D0()", "    if (ClausopolisProtected(*this)) { set_health_4039A0(100); return; }", True)

def collision(text):
    return body(text, "void Char::HandleCarImpact_5538A0(Car* pCar, u8 bUnknown, Fix16 x, Fix16 y)", """    if (!field_7C_pPed || field_7C_pPed->GetPedState_403990() == ped_state_1::dead_9 ||
        field_7C_pPed->GetPedState_403990() == ped_state_1::immobilized_8 ||
        field_C_ped_state_2 == ped_state_2::lying_on_floor_22) return;
    Fix16_Point direction(x, y);
    HandleGenericImpact_553E00(direction.atan2_40F790(), kFpPoint05_6FD9B0, kFP16Zero_6FD9E4, 0);""")

def particles(text):
    for sig in ("void ParticleManager::EmitBloodBurst_53E450(Fix16 x, Fix16 y, Fix16 z, Ang16 ang)",
                "void ParticleManager::SpawnBlood_53E880(Fix16 xpos, Fix16 ypos, Fix16 zpos)"):
        text = body(text, sig, "    return;")
    return text

edit("Ped.cpp", pedestrian)
edit("char.cpp", collision)
edit("ParticleManager.cpp", particles)
print("Candidate transformations applied; runtime validation required.")
