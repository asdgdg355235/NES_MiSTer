"""Check independent port clocks and dense parity banks in the mapped Yosys JSON."""
import json
import sys
from collections import Counter
from pathlib import Path

top = json.loads(Path(sys.argv[1]).read_text())["modules"]["component_resource"]
counts = Counter(cell["type"] for cell in top["cells"].values())
assert counts["altsyncram"] == 8 and counts["MISTRAL_MUL18X18"] == 9
assert not any("MLAB" in cell for cell in counts)
depths = []
for cell in top["cells"].values():
    if cell["type"] != "altsyncram":
        continue
    ports, params = cell["connections"], cell["parameters"]
    assert ports["clock0"] == top["ports"]["wr_clk"]["bits"]
    assert ports["clock1"] == top["ports"]["clk"]["bits"]
    assert ports["clock0"] != ports["clock1"]
    assert params["ram_block_type"] == "M10K" and params["address_reg_b"] == "CLOCK1"
    assert int(params["width_a"],2)==int(params["width_b"],2)==36
    depths.append(int(params["numwords_a"],2))
assert sorted(depths)==[512,576,576,576,648,648,648,729]
print("Bank depths",sorted(depths),"payload bits",36*sum(depths))
print("256x40 physical-block estimate",sum((depth+255)//256 for depth in depths))
print(dict(sorted(counts.items())))
