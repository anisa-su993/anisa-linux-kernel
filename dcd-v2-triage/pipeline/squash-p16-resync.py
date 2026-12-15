# r20: release commit (position 22).  DAX #3: the __cxl_dc_resync() prototype no
# longer splits cxl_rm_pending() from its comment; DAX #5: a forced chain that
# is dropped (a record could not be held, or a record of another type arrived)
# still resyncs with the extent list, as the device has taken the capacity.
# CXL #24 (second point): the rst says what happens when the list cannot be read.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "drivers/cxl/core/mbox.c"
edit(p, """ * the groups are gone by then, so only the device can still refuse it.
 */
static void __cxl_dc_resync(struct cxl_memdev_state *mds);

static int cxl_rm_pending(struct cxl_memdev_state *mds)
""", """ * the groups are gone by then, so only the device can still refuse it.
 */
static int cxl_rm_pending(struct cxl_memdev_state *mds)
""")
edit(p, """/*
 * Process a staged Release chain.
 *
 * A tag group is one logical allocation: naming any extent of a group
""", """static void __cxl_dc_resync(struct cxl_memdev_state *mds);

/*
 * Process a staged Release chain.
 *
 * A tag group is one logical allocation: naming any extent of a group
""")
edit(p, """		dev_warn_ratelimited(dev, "DC %s record inside an open %s chain; dropping the chain\\n",
				     cxl_dcd_evt_type_str(event->event_type),
				     cxl_dcd_evt_type_str(chain->event_type));
		cxl_dc_chain_abort(mds);
		chain->event_type = event->event_type;
	}
""", """		dev_warn_ratelimited(dev, "DC %s record inside an open %s chain; dropping the chain\\n",
				     cxl_dcd_evt_type_str(event->event_type),
				     cxl_dcd_evt_type_str(chain->event_type));
		cxl_dc_chain_abort(mds);
		/* The device has taken the capacity a forced chain named */
		if (chain->event_type == DCD_FORCED_CAPACITY_RELEASE)
			__cxl_dc_resync(mds);
		chain->event_type = event->event_type;
	}
""")
edit(p, """	if (chain->discard) {
		cxl_dc_chain_abort(mds);
		return -ENOMEM;
	}
""", """	if (chain->discard) {
		cxl_dc_chain_abort(mds);
		/* The device has taken the capacity a forced chain named */
		if (event->event_type == DCD_FORCED_CAPACITY_RELEASE)
			__cxl_dc_resync(mds);
		return -ENOMEM;
	}
""")
p = "Documentation/driver-api/cxl/linux/cxl-driver.rst"
edit(p, """Log overflows.  After an overflow the host drops a chain the lost
records may have belonged to, then reads the extent list and proceeds
as above.
""", """Log overflows.  After an overflow the host drops a chain the lost
records may have belonged to, then reads the extent list and proceeds
as above.  If the list cannot be read (ten attempts are made while it
keeps changing under the reader) the failure is logged and nothing is
released; the next overflow or forced release reads it again.
""")
print("applied")
