"""Apply the 0.7 snowball candidate after the validated 0.4 family-rules transformations."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) / "Source"

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("Expected exactly one source anchor: " + old[:120])
    return text.replace(old, new, 1)

def replace_body(text, signature, new):
    if text.count(signature) != 1:
        raise RuntimeError("Expected exactly one function: " + signature)
    start = text.index("{", text.index(signature))
    end = start + 1
    depth = 1
    while depth and end < len(text):
        depth += (text[end] == "{") - (text[end] == "}")
        end += 1
    if depth:
        raise RuntimeError("Unclosed function: " + signature)
    return text[:start+1] + "\n" + new + "\n}" + text[end:]

def prepend(text, signature, code):
    if text.count(signature) != 1:
        raise RuntimeError("Expected exactly one function: " + signature)
    start = text.index("{", text.index(signature))
    return text[:start+1] + "\n" + code + "\n" + text[start+1:]

def pedestrian(text):
    text = replace_once(text, '#include "Ped.hpp"', """#include "Ped.hpp"
#ifdef __EMSCRIPTEN__
#include <emscripten.h>
#endif
static u32 gClausopolisCombat[5] = {0, 0, 0, 0, 0};
#ifdef __EMSCRIPTEN__
extern "C" EMSCRIPTEN_KEEPALIVE const u32* clausopolis_combat_stats()
{
    return gClausopolisCombat;
}
#endif
""")
    # The unarmed attack is dispatched in ManageWeapon once per native ped update.
    # Legacy animation callbacks must no longer deal direct contact damage.
    text = replace_body(text, "void Ped::HandleClosePedInteraction_45CAA0()", "    return;")
    text = replace_body(text, "void Ped::TakeDamage(s16 damage)", """#ifdef GTA2_PORT
    if (Gta2Port_BlockFriendlyFire(this)) return;
#endif
    if (damage <= 0 || ClausopolisProtected(*this) || field_208_invulnerability > 0 ||
        field_278_ped_state_1 == ped_state_1::dead_9 ||
        field_278_ped_state_1 == ped_state_1::immobilized_8) return;
    if (field_216_health > damage)
    {
        field_216_health -= damage;
        return;
    }
    // Restore health before entering the native timed recovery state; it otherwise kills zero-health actors.
    field_216_health = 100;
    field_21C_bf.bAttacking = false;
    field_208_invulnerability = 80;
    PutOutFire();
    if (field_168_game_object && !field_16C_car)
    {
        ChangeNextPedState1_45C500(ped_state_1::immobilized_8);
        ChangeNextPedState2_45C540(ped_state_2::lying_on_floor_22);
        SetStateInitPending_433B50();
        ++gClausopolisCombat[2];
    }""")
    text = replace_body(text, "void Ped::SetOnFire()", "    return;")
    # Route recognised attack-object collisions into nonlethal damage rather than original burning,
    # projectile death, and graphic reactions. Other map/pickup collisions retain native handling.
    text = prepend(text, "char_type Ped::HandlePedHitByObject_45D000(Object_2C* pTargetPed)", """    if (!pTargetPed) return false;
    switch (pTargetPed->field_18_model)
    {
        case objects::pistol_bullet_265:
        case objects::machine_gun_bullet_254:
        case objects::shotgun_bullet_192:
        case objects::rocket_bullet_128:
        case objects::moving_molotov_138:
        case objects::fire_hitting_194:
        case objects::maybe_bullet_on_fire_198:
        case objects::object_195:
        case objects::electrobaton_bullet_277:
        {
            if (ClausopolisProtected(*this) ||
                field_278_ped_state_1 == ped_state_1::dead_9 ||
                field_278_ped_state_1 == ped_state_1::immobilized_8)
            {
                ++gClausopolisCombat[3];
                return true;
            }
            if (pTargetPed->get_field_26_420FF0())
            {
                field_204_killer_id = gPedRefTable_7F8_703398->GetPedId_420F10(pTargetPed->get_field_26_420FF0());
                field_264_killer_id_timer = 50;
            }
#ifdef GTA2_PORT
            if (Gta2Port_BlockFriendlyFire(this)) return true;
#endif
            ++gClausopolisCombat[1];
            // Preserve the native mission hit notification without invoking a fatal hit reaction.
            gScriptManager_6F8060->RecordWeaponHit_512C00(field_200_id, pTargetPed->field_18_model, 1);
            TakeDamage(25);
            return true;
        }
        default:
            break;
    }""")
    text = replace_once(text, "    Weapon_30* pWeapon = Ped::GetWeaponFromPed_46F110();\n    if (Ped::PedTypeIs_45EDE0(ped_type::player_2))",
        """    Weapon_30* pWeapon = Ped::GetWeaponFromPed_46F110();
    // Reuse the otherwise unused, already-initialized per-ped byte as a bounded cooldown.
    if (field_261_unused > 0) --field_261_unused;
    const bool is_player = PedTypeIs_45EDE0(ped_type::player_2);
    if (!field_16C_car && (!pWeapon || (!is_player && field_21C_bf.bNoWeapon)))
    {
        if (!field_168_game_object || !field_21C_bf.bAttacking ||
            field_278_ped_state_1 == ped_state_1::dead_9 ||
            field_278_ped_state_1 == ped_state_1::immobilized_8 || field_261_unused != 0) return;
        if (!field_267_ped_ref_idx)
            field_267_ped_ref_idx = gPedRefTable_7F8_703398->AllocForPed_59B060(field_200_id);
        if (!field_267_ped_ref_idx) return;
        field_261_unused = 15;
        Ang16 aim = GetRotation();
        if (!is_player && field_14C_internal_target_ped &&
            field_14C_internal_target_ped->IsActive_433B40())
        {
            Fix16_Point direction(field_14C_internal_target_ped->get_cam_x() - get_cam_x(),
                                  field_14C_internal_target_ped->get_cam_y() - get_cam_y());
            aim = direction.atan2_40F790();
        }
        Fix16_Point offset;
        offset.FromPolar_41E210(Fix16(0x1000, 0), aim);
        Fix16_Point velocity = GetVelocityVector_45B520();
        Weapon_30 snowball;
        snowball.set_pPed_4CCA10(this);
        // Native projectile allocation, owner tracking, movement and wall collision.
        if (snowball.spawn_bullet_5DCF60(objects::pistol_bullet_265,
            get_cam_x() + offset.x, get_cam_y() + offset.y, get_cam_z(), aim, velocity))
            ++gClausopolisCombat[0];
        else
            ++gClausopolisCombat[4];
        return;
    }
    if (Ped::PedTypeIs_45EDE0(ped_type::player_2))""")
    text = replace_body(text, "void Ped::MeleeAttackStateMachine_46B670()", """    Ped* target = field_14C_internal_target_ped;
    field_21C_bf.bAttacking = false;
    if (!target || !target->IsActive_433B40() ||
        target->GetPedState_403990() == ped_state_1::dead_9 ||
        ClausopolisProtected(*target))
    {
        field_226_internal_objective_status = 2;
        return;
    }
    if (target->GetPedState2_433B60() == ped_state_2::lying_on_floor_22)
    {
        field_226_internal_objective_status = 1;
        return;
    }
    if (!field_168_game_object || field_278_ped_state_1 == ped_state_1::immobilized_8) return;
    gDistanceToTarget_678750 = Fix16::MaxAbsDistance_42A6B0(
        get_cam_x(), get_cam_y(), target->get_cam_x(), target->get_cam_y());
    if (target->field_16C_car || gDistanceToTarget_678750 > Fix16(2) ||
        !abs_sub_less_than_epislon_45AE40(get_cam_z(), target->get_cam_z()))
    {
        Ped::UpdateMovementTowardsTarget_4672E0(gDistanceToTarget_678750, ped_move_target_type::internal_target_ped_0);
        return;
    }
    field_21C_bf.bNoWeapon = true;
    field_21C_bf.bAttacking = true;
    ChangeNextPedState1_45C500(ped_state_1::standing_still_7);
    ChangeNextPedState2_45C540(ped_state_2::ped2_staying_14);""")
    return text

def weapon(text):
    return replace_once(text,
        "    Object_2C* pNewBullet = gObject_5C_6F8F84->NewPhysicsObj_5299B0(bullet_type, xpos, ypos, zpos, rot);",
        "    Object_2C* pNewBullet = gObject_5C_6F8F84->NewPhysicsObj_5299B0(bullet_type, xpos, ypos, zpos, rot);\n    if (!pNewBullet) return NULL;")

for name, fn in (("Ped.cpp", pedestrian), ("Weapon_30.cpp", weapon)):
    path = root / name
    old = path.read_text()
    new = fn(old)
    assert new != old
    path.write_text(new)
    print("Applied", name)
print("0.7 source candidate applied. Compilation and runtime validation still required.")
