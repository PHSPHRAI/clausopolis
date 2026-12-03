"""Apply the map-boundary crash fix retained from the 0.7.1 binary hotfix."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"Source"
def insert(file, anchor, addition):
    path=root/file
    text=path.read_text()
    if text.count(anchor)!=1:
        raise RuntimeError("Expected one pinned source anchor: "+anchor)
    path.write_text(text.replace(anchor,anchor+"\n"+addition,1))
insert("PathFinder_2FD4.cpp",
       "char_type PathFinder_2FD4::CanMoveDiagonally_554110(u8 desired_xpos, u8 desired_ypos)\n{\n\n    gPathFinder_SlopeZDelta_6FDEEC = 0;",
       """    // Match the cardinal-move boundary margin; don't probe signed neighbours of a wrapped coordinate.
    if (field_25_xpos < 2 || field_25_xpos > 253 ||
        field_26_ypos < 2 || field_26_ypos > 253 ||
        desired_xpos < 2 || desired_xpos > 253 ||
        desired_ypos < 2 || desired_ypos > 253)
        return false;""")
insert("map_0x370.cpp",
       "gmp_block_info* Map_0x370::get_block_4DFE10(s32 x_coord, s32 y_coord, s32 z_coord)\n{",
       "    if (x_coord < 0 || x_coord > 255 || y_coord < 0 || y_coord > 255) return 0;")
insert("map_0x370.cpp",
       "gmp_block_info* Map_0x370::GetEffectiveBlock_4DFE60(s32 x, s32 y, s32 z)\n{",
       "    if (x < 0 || x > 255 || y < 0 || y > 255) return 0;")
print("Applied 0.7.1 boundary guards.")
