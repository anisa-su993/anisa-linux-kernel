# r17: 566501830c adds extents_scanned to struct cxl_dax_region right where
# commit 5 now records the memdev.  Keep both fields.
p = "drivers/cxl/cxl.h"
s = open(p).read()
old = """	struct cxl_endpoint_decoder *cxled;
<<<<<<< HEAD
	struct cxl_memdev *cxlmd;
=======
	/* Set once the probe has read the device's pre-existing extents. */
	bool extents_scanned;
>>>>>>> 566501830
"""
# the marker's abbreviation length depends on the clone (r19: 9 digits, not 10)
import re
s = re.sub(r">>>>>>> 566501830[0-9a-f]* \(cxl/region: Read existing extents when the dax region probes\)\n",
           ">>>>>>> 566501830\n", s)
new = """	struct cxl_endpoint_decoder *cxled;
	struct cxl_memdev *cxlmd;
	/* Set once the probe has read the device's pre-existing extents. */
	bool extents_scanned;
"""
assert s.count(old) == 1, s.count(old)
open(p, "w").write(s.replace(old, new))
