# r21: mock commit (position 20).  Sweep D33: partitions_returned, which
# counts partition[], is set before the array is written.
def edit(p, old, new):
    s = open(p).read()
    assert s.count(old) == 1, (p, s.count(old), old[:60])
    open(p, "w").write(s.replace(old, new))

p = "tools/testing/cxl/test/mem.c"
edit(p, """	partition_start_idx = dc_config->start_partition_index;
	partition_ret_cnt = 0;
	for (i = partition_start_idx;
	     i < NUM_MOCK_DC_REGIONS && partition_ret_cnt < partition_requested;
	     i++) {
		memcpy(&resp->partition[partition_ret_cnt],
		       &mdata->dc_partitions[i],
		       sizeof(resp->partition[partition_ret_cnt]));
		partition_ret_cnt++;
	}
	resp->avail_partition_count = NUM_MOCK_DC_REGIONS;
	resp->partitions_returned = partition_ret_cnt;
	cmd->size_out = struct_size(resp, partition, partition_ret_cnt);
""", """	partition_start_idx = dc_config->start_partition_index;
	partition_ret_cnt = 0;
	if (partition_start_idx < NUM_MOCK_DC_REGIONS)
		partition_ret_cnt = min(partition_requested,
					NUM_MOCK_DC_REGIONS - partition_start_idx);
	/* partition[] is counted by partitions_returned: set it first */
	resp->partitions_returned = partition_ret_cnt;
	for (i = 0; i < partition_ret_cnt; i++)
		memcpy(&resp->partition[i],
		       &mdata->dc_partitions[partition_start_idx + i],
		       sizeof(resp->partition[i]));
	resp->avail_partition_count = NUM_MOCK_DC_REGIONS;
	cmd->size_out = struct_size(resp, partition, partition_ret_cnt);
""")
print("applied")
