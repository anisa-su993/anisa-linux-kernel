# mock1: (21, D23/D25) Clear Event Records checks the payload size and that
# every handle names a logged record before touching the ring.
p = 'tools/testing/cxl/test/mem.c'
s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)

rep('''	dev_dbg(dev, "Clearing event %u; record %u\\n",
		handle, log->current_handle);
	record = log->events[handle];
''', '''	dev_dbg(dev, "Clearing event %u; record %u\\n",
		handle, log->current_handle);
	if (!handle || handle >= CXL_TEST_EVENT_ARRAY_SIZE) {
		dev_err(dev, "Mock event handle %u out of range\\n", handle);
		return;
	}
	record = log->events[handle];
''')
rep('''	pl = cmd->payload_in;
	log_type = pl->event_log;
	if (log_type >= CXL_EVENT_TYPE_MAX)
		return -EINVAL;
''', '''	pl = cmd->payload_in;
	if (cmd->size_in < struct_size(pl, handles, pl->nr_recs))
		return -EINVAL;
	log_type = pl->event_log;
	if (log_type >= CXL_EVENT_TYPE_MAX)
		return -EINVAL;
''')
rep('''		if (handle != le16_to_cpu(pl->handles[nr])) {
			dev_err(dev, "Clearing events out of order %u %u\\n",
				handle, le16_to_cpu(pl->handles[nr]));
			return -EINVAL;
		}
	}

''', '''		if (handle != le16_to_cpu(pl->handles[nr])) {
			dev_err(dev, "Clearing events out of order %u %u\\n",
				handle, le16_to_cpu(pl->handles[nr]));
			return -EINVAL;
		}
	}
	/* Invalid Handle: more handles than records logged */
	if (nr < pl->nr_recs) {
		dev_err(dev, "Clearing %u events; only %d logged\\n",
			pl->nr_recs, nr);
		return -EINVAL;
	}

''')
open(p, 'w').write(s)
print("mock1 ok")
