"""0.7.2 impact, E.L.F. and hospital candidate; run after 0.7.1 source patches."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"Source"
def once(s,a,b):
    if s.count(a)!=1: raise RuntimeError("Expected one anchor: "+a[:160])
    return s.replace(a,b,1)
def body(s,sig,code):
    if s.count(sig)!=1: raise RuntimeError("Expected one signature: "+sig)
    a=s.index("{",s.index(sig)); b=a+1; depth=1
    while depth and b<len(s):
        depth+=(s[b]=="{")-(s[b]=="}"); b+=1
    if depth: raise RuntimeError("Unclosed function: "+sig)
    return s[:a+1]+"\n"+code+"\n}"+s[b:]
def prepend(s,sig,code):
    return once(s,sig+"\n{",sig+"\n{\n"+code)
def edit(name,fn):
    p=root/name; old=p.read_text(); new=fn(old)
    if old==new: raise RuntimeError("No changes: "+name)
    p.write_text(new); print("Patched",name)
def ped(s):
    s=once(s,"field_269_unused = -1;","field_269_unused = 0;")
    s=once(s,"    const u8 remap = this->field_244_remap;\n    Reset_45AFC0();","    const u8 remap = this->field_244_remap;\n    const char_type remaining_knockouts = field_269_unused >= 3 ? 0 : field_269_unused;\n    Reset_45AFC0();\n    field_269_unused = remaining_knockouts;")
    s=body(s,"void Ped::TakeDamage(s16 damage)", """#ifdef GTA2_PORT
    if (Gta2Port_BlockFriendlyFire(this)) return;
#endif
    if (damage <= 0 || field_278_ped_state_1 == ped_state_1::dead_9 ||
        field_278_ped_state_1 == ped_state_1::immobilized_8 || field_208_invulnerability ||
        !field_168_game_object || field_16C_car) return;
    const bool player = PedTypeIs_45EDE0(ped_type::player_2);
    if (player && field_15C_player && field_15C_player->HasPowerUp_434920(power_up_indices::Armor_3))
    {
        field_15C_player->DecPowerUp_434940(power_up_indices::Armor_3);
        return;
    }
    if (player && field_216_health > damage)
    {
        field_216_health -= damage;
        return;
    }
    if (player) { if (field_269_unused < 3) ++field_269_unused; }
    // NPCs have no health loss from this handler. All actors recover using native states.
    field_216_health = 100;
    field_21C_bf.bAttacking = false;
    field_208_invulnerability = 80;
    PutOutFire();
    ChangeNextPedState1_45C500(ped_state_1::immobilized_8);
    ChangeNextPedState2_45C540(ped_state_2::lying_on_floor_22);
    SetStateInitPending_433B50();
    ++gClausopolisCombat[2];""")
    s=once(s,"""            if (ClausopolisProtected(*this) ||
                field_278_ped_state_1 == ped_state_1::dead_9 ||
                field_278_ped_state_1 == ped_state_1::immobilized_8)
            {
                ++gClausopolisCombat[3];
                return true;
            }""","""            if (field_278_ped_state_1 == ped_state_1::dead_9 ||
                field_278_ped_state_1 == ped_state_1::immobilized_8 ||
                field_208_invulnerability)
            {
                ++gClausopolisCombat[3];
                return true;
            }""")
    s=once(s,"            TakeDamage(25);\n            return true;","""            const bool heavy = pTargetPed->field_18_model == objects::rocket_bullet_128 ||
                pTargetPed->field_18_model == objects::shotgun_bullet_192 ||
                pTargetPed->field_18_model == objects::moving_molotov_138;
            if (PedTypeIs_45EDE0(ped_type::player_2))
            {
                TakeDamage(heavy ? 50 : 25);
                if (field_278_ped_state_1 == ped_state_1::immobilized_8) return true;
            }
            if (field_168_game_object && !field_16C_car && pTargetPed->field_4)
            {
                // Safe native horizontal impact; never enter the lethal impact variant.
                field_168_game_object->HandleGenericImpact_553E00(pTargetPed->field_4->field_0,
                    Fix16(heavy ? 0x900 : 0x400, 0), Fix16(0), 0);
            }
            return true;""")
    # Restore the original arrest intent for emergency melee officers, without direct punch damage.
    s=once(s,"""    if (target->GetPedState2_433B60() == ped_state_2::lying_on_floor_22)
    {
        field_226_internal_objective_status = 1;
        return;
    }""","""    const bool elf_officer = field_240_occupation == ped_ocupation_enum::police ||
        field_240_occupation == ped_ocupation_enum::swat ||
        field_240_occupation == ped_ocupation_enum::fbi;
    if (target->GetPedState2_433B60() == ped_state_2::lying_on_floor_22)
    {
        if (elf_officer && !bStartNetworkGame_7081F0 &&
            target->PedTypeIs_45EDE0(ped_type::player_2) &&
            target->field_20A_wanted_points > 0 &&
            Fix16::MaxAbsDistance_42A6B0(get_cam_x(), get_cam_y(), target->get_cam_x(), target->get_cam_y()) <= Fix16(1) &&
            abs_sub_less_than_epislon_45AE40(get_cam_z(), target->get_cam_z()))
        {
            target->field_21C_bf.bBusted = true;
            SetVoiceEvent_IfBit24Clear_433DD0(18);
        }
        field_226_internal_objective_status = 1;
        return;
    }""")
    return s
def player(s):
    s=once(s,"if (field_2C4_player_ped->GetPedState_403990() == ped_state_1::dead_9 && !field_640_busted)",
        "if ((field_2C4_player_ped->GetPedState_403990() == ped_state_1::dead_9 ||\n             field_2C4_player_ped->field_269_unused >= 3 ||\n             (field_28_bWastedOrBusted && !field_640_busted)) && !field_640_busted)")
    return s
def character(s):
    s=prepend(s,"void Char_B4::HandleGenericImpact_553E00(Ang16 ang, Fix16 a3, Fix16 a4, char_type a5)","""    if (!field_7C_pPed || !field_80_sprite_ptr ||
        field_7C_pPed->field_278_ped_state_1 == ped_state_1::immobilized_8 ||
        field_7C_pPed->field_278_ped_state_1 == ped_state_1::dead_9) return;
    // Normalise all native impact variants to recoverable horizontal motion.
    if (a5 != 0 && field_7C_pPed->PedTypeIs_45EDE0(ped_type::player_2))
    {
        field_7C_pPed->TakeDamage(a5 == 2 ? 50 : 25);
        if (field_7C_pPed->field_278_ped_state_1 == ped_state_1::immobilized_8) return;
    }
    a5 = 0;
    a4 = kFP16Zero_6FD9E4;""")
    s=once(s,"""        if (!field_7C_pPed->field_267_ped_ref_idx)
        {
            field_7C_pPed->field_267_ped_ref_idx = gPedRefTable_7F8_703398->AllocForPed_59B060(field_7C_pPed->field_200_id);
        }
        field_7C_pPed->field_184_pObj2C->SetDamageOwner_529080""","""        if (!field_7C_pPed->field_184_pObj2C ||
            !field_7C_pPed->field_184_pObj2C->field_10_obj_3c ||
            !field_7C_pPed->field_184_pObj2C->field_4)
        {
            if (field_7C_pPed->field_184_pObj2C)
                field_7C_pPed->field_184_pObj2C->RequestRemoval_5290A0();
            field_7C_pPed->field_184_pObj2C = 0;
            field_7C_pPed->ChangeNextPedState1_45C500(ped_state_1::immobilized_8);
            field_7C_pPed->field_27C_ped_state_2 = ped_state_2::lying_on_floor_22;
            field_16_state_init_pending = 1;
            return;
        }
        if (!field_7C_pPed->field_267_ped_ref_idx)
        {
            field_7C_pPed->field_267_ped_ref_idx = gPedRefTable_7F8_703398->AllocForPed_59B060(field_7C_pPed->field_200_id);
        }
        field_7C_pPed->field_184_pObj2C->SetDamageOwner_529080""")
    # Pool expiry must not kill a recovering character.
    old="""                    field_7C_pPed->Kill_46F9D0();
                    Set_F8_ped_state_1_433910(9);
                    field_C_ped_state_2 = 15;
                    field_7C_pPed->field_278_ped_state_1 = ped_state_1::dead_9;
                    field_7C_pPed->field_27C_ped_state_2 = ped_state_2::Unknown_15;
                    return;"""
    new="""                    field_7C_pPed->field_184_pObj2C = 0;
                    field_184_pObj2C = 0;
                    field_7C_pPed->set_health_4039A0(100);
                    field_7C_pPed->field_27C_ped_state_2 = ped_state_2::lying_on_floor_22;
                    field_C_ped_state_2 = ped_state_2::lying_on_floor_22;
                    field_16_state_init_pending = 1;
                    return;"""
    if s.count(old)!=2: raise RuntimeError("Impact recovery anchors changed")
    s=s.replace(old,new)
    s=once(s,"                    field_C_ped_state_2 = 26;\n                }\n                if (!field_7C_pPed->field_184_pObj2C)","                    field_C_ped_state_2 = 24;\n                }\n                if (!field_7C_pPed->field_184_pObj2C || !field_7C_pPed->field_184_pObj2C->field_4 || !field_7C_pPed->field_184_pObj2C->field_10_obj_3c)")
    s=body(s,"void Char_B4::HandleCarImpact_5538A0(Car_BC* pCar, u8 bUnknown, Fix16 x, Fix16 y)","""    if (!field_7C_pPed || field_7C_pPed->GetPedState_403990() == ped_state_1::dead_9 ||
        field_7C_pPed->GetPedState_403990() == ped_state_1::immobilized_8 ||
        field_7C_pPed->field_208_invulnerability) return;
    if (pCar && pCar->field_54_driver &&
        pCar->field_54_driver->PedTypeIs_45EDE0(ped_type::player_2) && gHud_2B00_706620)
    {
        static wchar_t naughty[] = L"NAUGHTY";
        gHud_2B00_706620->field_111C_message.ShowMessage_5D1A00(naughty, hud_message_priority::normal_1);
        pCar->field_54_driver->add_wanted_points_470160(20);
    }
    if (field_7C_pPed->PedTypeIs_45EDE0(ped_type::player_2))
    {
        field_7C_pPed->TakeDamage(50);
        if (field_7C_pPed->field_278_ped_state_1 == ped_state_1::immobilized_8) return;
    }
    Fix16_Point direction(x, y);
    HandleGenericImpact_553E00(direction.atan2_40F790(), dword_6FD9B0, kFP16Zero_6FD9E4, 0);""")
    return s
def car(s):
    s=once(s,"MATCH_FUNC(0x43d840)\nvoid Car_BC::HandleCarExplosion_43D840(s32 type)", """static void ClausopolisEvacuate(Ped* ped, Car_BC* car, bool driver)
{
    if (!ped || !car) return;
    Fix16 x = car->field_50_car_sprite->field_14_xy.x;
    Fix16 y = car->field_50_car_sprite->field_14_xy.y;
    Fix16 z = car->field_50_car_sprite->field_1C_zpos;
    // Reuse the native door position if the car has a usable door index.
    ped->field_154_target_to_enter = car;
    if (ped->FindUsableCarDoor_467090())
        car->GetDoorWorldPosition_43B5A0(ped->field_24C_target_car_door, &x, &y);
    if (driver && car->field_54_driver == ped) car->ClearDriver_4407F0();
    ped->field_16C_car = 0;
    ped->field_154_target_to_enter = 0;
    ped->field_150_target_objective_car = 0;
    ped->set_health_4039A0(100);
    ped->PutOutFire();
    ped->field_278_ped_state_1 = ped_state_1::walking_0;
    ped->field_27C_ped_state_2 = ped_state_2::ped2_walking_0;
    ped->SetObjective2_463830(objectives_enum::no_obj_0, 9999);
    if (ped->field_168_game_object || ped->AllocCharB4_45C830(x, y, z))
    {
        ped->SetRemap_433C10(ped->get_remap_433BA0());
        ped->field_208_invulnerability = 100;
        if (!ped->PedTypeIs_45EDE0(ped_type::player_2))
            ped->SetObjective(objectives_enum::objective_28, 9999);
    }
    else if (ped->PedTypeIs_45EDE0(ped_type::player_2))
    {
        // Exhausted character pool: request the native hospital recovery, not an invalid sprite access.
        ped->field_269_unused = 3;
    }
    else
    {
        // No dangling vehicle reference if an exhausted character pool cannot render the evacuated ped.
        ped->Deallocate_45EB60();
    }
}

MATCH_FUNC(0x43d840)
void Car_BC::HandleCarExplosion_43D840(s32 type)""")
    # Restrict the change to the explosion path, not scripted cleanup or vehicle despawn.
    s=once(s,"        KillContainedPeds_43DB80();\n\n        ApplyExplosionImpulse_443710",
        """        if (field_54_driver) ClausopolisEvacuate(field_54_driver, this, true);
        while (Ped* passenger = field_4_passengers_list.RemoveFirstPed_471320())
            ClausopolisEvacuate(passenger, this, false);

        ApplyExplosionImpulse_443710""")
    for old,new in [("AttachLight_443F30(171, 255, -10, -16)","AttachLight_443F30(171, 0x20FF40, -10, -16)"),("AttachLight_443F30(171, 255, -10, 32)","AttachLight_443F30(171, 0x20FF40, -10, 32)"),("AttachLight_443F30(173, 255, -10, -32)","AttachLight_443F30(173, 0x20FF40, -10, -32)")]:
        s=once(s,old,new)
    return s
def hud(s):
    s=once(s,"""    // Draw debug stuff
    if (bDo_show_instruments_67D64C)""","""    // Three recoveries are separate from the legacy life counter.
    const s32 used = gGame_0x40_67E008->field_38_orf1->GetPlayerPed_41D020()->field_269_unused;
    const s32 hearts = used < 0 ? 3 : (used >= 3 ? 0 : 3 - used);
    for (s32 i = 0; i < 3; ++i)
        DrawFigureScaled_5D7670(6, i < hearts ? 109 : 110, (u32)(448 + i * 23), (u32)52, kAngZero_706610, 2, 0, 0, 0);
    // Draw debug stuff
    if (bDo_show_instruments_67D64C)""")
    return s
for name,fn in [("Ped.cpp",ped),("Player.cpp",player),("char.cpp",character),("Car_BC.cpp",car),("Hud.cpp",hud)]:
    edit(name,fn)
print("0.7.2 candidate source transformations applied.")
