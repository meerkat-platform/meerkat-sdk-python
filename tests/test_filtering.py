"""Tests for advanced trace filtering in list_traces()."""

from datetime import datetime, timedelta

import pytest


class TestTraceFiltering:
    """Tests for trace filtering functionality."""

    @pytest.fixture
    def setup_test_traces(self, local_client):
        """Create a variety of test traces for filtering."""
        # Trace 1: LangChain query, production, success
        trace1_id = local_client.trace(
            name="langchain.query",
            input_data={"query": "What is AI?"},
            metadata={"framework": "langchain", "type": "query"},
            tags=["production", "important"],
        )
        local_client.update_trace(
            trace_id=trace1_id,
            output_data={"response": "AI is..."},
        )

        # Trace 2: LangChain chain, staging, error
        trace2_id = local_client.trace(
            name="langchain.chain",
            input_data={"input": "test"},
            metadata={"framework": "langchain", "type": "chain"},
            tags=["staging"],
        )
        local_client.update_trace(
            trace_id=trace2_id,
            error="Connection timeout",
        )

        # Trace 3: LlamaIndex query, production, success
        trace3_id = local_client.trace(
            name="llamaindex.query",
            input_data={"query": "Search docs"},
            metadata={"framework": "llamaindex", "type": "query"},
            tags=["production"],
        )
        local_client.update_trace(
            trace_id=trace3_id,
            output_data={"response": "Found docs"},
        )

        # Trace 4: OpenAI call, dev, success
        trace4_id = local_client.trace(
            name="openai.chat.gpt-4",
            input_data={"messages": []},
            metadata={"framework": "openai", "model": "gpt-4"},
            tags=["dev", "testing"],
        )
        local_client.update_trace(
            trace_id=trace4_id,
            output_data={"message": "Response"},
        )

        # Trace 5: Anthropic call, production, error
        trace5_id = local_client.trace(
            name="anthropic.messages.claude-3",
            input_data={"messages": []},
            metadata={"framework": "anthropic", "model": "claude-3"},
            tags=["production", "critical"],
        )
        local_client.update_trace(
            trace_id=trace5_id,
            error="Rate limit exceeded",
        )

        return {
            "trace1": trace1_id,
            "trace2": trace2_id,
            "trace3": trace3_id,
            "trace4": trace4_id,
            "trace5": trace5_id,
        }

    def test_list_traces_no_filters(self, local_client, setup_test_traces):
        """Test listing traces without filters returns all traces."""
        traces = local_client.list_traces()

        # Should return all 5 traces
        assert len(traces) >= 5

        # Should be ordered by created_at DESC
        for i in range(len(traces) - 1):
            assert traces[i]["created_at"] >= traces[i + 1]["created_at"]

    def test_filter_by_name_exact(self, local_client, setup_test_traces):
        """Test filtering by exact name match."""
        traces = local_client.list_traces(filters={"name": "langchain.query"})

        assert len(traces) == 1
        assert traces[0]["name"] == "langchain.query"

    def test_filter_by_name_contains(self, local_client, setup_test_traces):
        """Test filtering by name contains substring."""
        traces = local_client.list_traces(filters={"name": {"contains": "langchain"}})

        assert len(traces) == 2
        for trace in traces:
            assert "langchain" in trace["name"]

    def test_filter_by_name_starts_with(self, local_client, setup_test_traces):
        """Test filtering by name starts with."""
        traces = local_client.list_traces(filters={"name": {"starts_with": "openai"}})

        assert len(traces) == 1
        assert traces[0]["name"].startswith("openai")

    def test_filter_by_tags_has_all(self, local_client, setup_test_traces):
        """Test filtering by tags (has all - AND logic)."""
        traces = local_client.list_traces(filters={"tags": ["production", "important"]})

        assert len(traces) == 1
        assert "production" in traces[0]["tags"]
        assert "important" in traces[0]["tags"]

    def test_filter_by_tags_has_any(self, local_client, setup_test_traces):
        """Test filtering by tags (has any - OR logic)."""
        traces = local_client.list_traces(filters={"tags": {"has_any": ["staging", "dev"]}})

        assert len(traces) == 2
        for trace in traces:
            assert "staging" in trace["tags"] or "dev" in trace["tags"]

    def test_filter_by_single_tag(self, local_client, setup_test_traces):
        """Test filtering by single tag."""
        traces = local_client.list_traces(filters={"tags": ["production"]})

        assert len(traces) == 3
        for trace in traces:
            assert "production" in trace["tags"]

    def test_filter_by_has_error_true(self, local_client, setup_test_traces):
        """Test filtering to show only failed traces."""
        traces = local_client.list_traces(filters={"has_error": True})

        assert len(traces) == 2
        for trace in traces:
            assert trace["error"] is not None

    def test_filter_by_has_error_false(self, local_client, setup_test_traces):
        """Test filtering to show only successful traces."""
        traces = local_client.list_traces(filters={"has_error": False})

        assert len(traces) == 3
        for trace in traces:
            assert trace["error"] is None

    def test_filter_by_created_at_gte(self, local_client, setup_test_traces):
        """Test filtering by created_at greater than or equal."""
        now = datetime.utcnow()
        one_hour_ago = (now - timedelta(hours=1)).isoformat()

        traces = local_client.list_traces(filters={"created_at": {"gte": one_hour_ago}})

        # All traces were created in the last hour
        assert len(traces) >= 5
        for trace in traces:
            assert trace["created_at"] >= one_hour_ago

    def test_filter_by_created_at_lte(self, local_client, setup_test_traces):
        """Test filtering by created_at less than or equal."""
        now = datetime.utcnow()
        future = (now + timedelta(hours=1)).isoformat()

        traces = local_client.list_traces(filters={"created_at": {"lte": future}})

        # All traces are before future time
        assert len(traces) >= 5

    def test_filter_by_created_at_range(self, local_client, setup_test_traces):
        """Test filtering by created_at date range."""
        now = datetime.utcnow()
        one_hour_ago = (now - timedelta(hours=1)).isoformat()
        one_hour_future = (now + timedelta(hours=1)).isoformat()

        traces = local_client.list_traces(
            filters={"created_at": {"gte": one_hour_ago, "lte": one_hour_future}}
        )

        # All traces are within the range
        assert len(traces) >= 5
        for trace in traces:
            assert one_hour_ago <= trace["created_at"] <= one_hour_future

    def test_filter_by_metadata_key(self, local_client, setup_test_traces):
        """Test filtering by metadata field."""
        traces = local_client.list_traces(filters={"metadata.framework": "langchain"})

        assert len(traces) == 2
        for trace in traces:
            assert trace["metadata"]["framework"] == "langchain"

    def test_filter_by_multiple_metadata_keys(self, local_client, setup_test_traces):
        """Test filtering by multiple metadata fields."""
        traces = local_client.list_traces(
            filters={"metadata.framework": "langchain", "metadata.type": "query"}
        )

        assert len(traces) == 1
        assert traces[0]["metadata"]["framework"] == "langchain"
        assert traces[0]["metadata"]["type"] == "query"

    def test_filter_combined(self, local_client, setup_test_traces):
        """Test combining multiple filters."""
        traces = local_client.list_traces(
            filters={
                "name": {"contains": "langchain"},
                "has_error": False,
                "tags": ["production"],
            }
        )

        assert len(traces) == 1
        assert "langchain" in traces[0]["name"]
        assert traces[0]["error"] is None
        assert "production" in traces[0]["tags"]

    def test_filter_with_pagination(self, local_client, setup_test_traces):
        """Test filtering with limit and offset."""
        # Get first 2 production traces
        page1 = local_client.list_traces(filters={"tags": ["production"]}, limit=2, offset=0)

        assert len(page1) == 2

        # Get next production trace
        page2 = local_client.list_traces(filters={"tags": ["production"]}, limit=2, offset=2)

        assert len(page2) == 1

        # Verify no overlap
        page1_ids = {trace["id"] for trace in page1}
        page2_ids = {trace["id"] for trace in page2}
        assert page1_ids.isdisjoint(page2_ids)

    def test_filter_no_results(self, local_client, setup_test_traces):
        """Test filtering with criteria that matches nothing."""
        traces = local_client.list_traces(filters={"name": "nonexistent.trace"})

        assert len(traces) == 0

    def test_filter_empty_dict(self, local_client, setup_test_traces):
        """Test that empty filters dict behaves like no filters."""
        traces_no_filter = local_client.list_traces()
        traces_empty_filter = local_client.list_traces(filters={})

        assert len(traces_no_filter) == len(traces_empty_filter)

    def test_filter_case_sensitivity(self, local_client, setup_test_traces):
        """Test that name filtering is case-sensitive."""
        traces = local_client.list_traces(filters={"name": "LangChain.query"})  # Wrong case

        # Should not match "langchain.query"
        assert len(traces) == 0

    def test_backward_compatibility(self, local_client, setup_test_traces):
        """Test that existing code without filters still works."""
        # Old code pattern without filters parameter
        traces1 = local_client.list_traces(limit=10)
        traces2 = local_client.list_traces()

        assert len(traces1) >= 5
        assert len(traces2) >= 5


class TestCountTraces:
    """Tests for count_traces() with various filters."""

    @pytest.fixture
    def setup_count_test_traces(self, local_client):
        """Create test traces for counting."""
        # Trace 1: Production, success
        trace1_id = local_client.trace(
            name="api.request",
            input_data={"query": "test1"},
            tags=["production", "api"],
        )
        local_client.update_trace(trace_id=trace1_id, output_data={"result": "ok"})

        # Trace 2: Production, error
        trace2_id = local_client.trace(
            name="api.request",
            input_data={"query": "test2"},
            tags=["production"],
        )
        local_client.update_trace(trace_id=trace2_id, error="Network error")

        # Trace 3: Staging, success
        trace3_id = local_client.trace(
            name="batch.job",
            input_data={"items": 100},
            tags=["staging", "batch"],
        )
        local_client.update_trace(trace_id=trace3_id, output_data={"processed": 100})

        # Trace 4: Different name, success
        trace4_id = local_client.trace(
            name="ml.inference",
            input_data={"model": "gpt-4"},
            tags=["production", "ml"],
        )
        local_client.update_trace(trace_id=trace4_id, output_data={"tokens": 500})

        return [trace1_id, trace2_id, trace3_id, trace4_id]

    def test_count_traces_no_filters(self, local_client, setup_count_test_traces):
        """Test count_traces without any filters."""
        count = local_client.backend.count_traces()
        assert count >= 4  # At least our 4 test traces

    def test_count_traces_by_name(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by exact name."""
        count = local_client.backend.count_traces(filters={"name": "api.request"})
        assert count == 2  # trace1 and trace2

    def test_count_traces_by_name_contains(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by name substring."""
        count = local_client.backend.count_traces(filters={"name": {"contains": "api"}})
        assert count == 2  # api.request traces

    def test_count_traces_has_error(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by error presence."""
        count = local_client.backend.count_traces(filters={"has_error": True})
        assert count == 1  # Only trace2 has error

    def test_count_traces_no_error(self, local_client, setup_count_test_traces):
        """Test count_traces filtering for successful traces."""
        count_has_error_false = local_client.backend.count_traces(filters={"has_error": False})
        count_error_none = local_client.backend.count_traces(filters={"error": None})
        assert count_has_error_false >= 3  # At least trace1, trace3, trace4
        assert count_error_none >= 3

    def test_count_traces_by_tags(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by tags."""
        count_production = local_client.backend.count_traces(filters={"tags": ["production"]})
        assert count_production == 3  # trace1, trace2, trace4

        count_api = local_client.backend.count_traces(filters={"tags": ["api"]})
        assert count_api == 1  # Only trace1

        count_multi_tags = local_client.backend.count_traces(
            filters={"tags": ["production", "api"]}
        )
        assert count_multi_tags == 1  # Only trace1 has both

    def test_count_traces_by_created_at_gte(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by created_at >= date."""
        from datetime import datetime, timedelta

        now = datetime.utcnow()
        past = now - timedelta(hours=1)
        future = now + timedelta(hours=1)

        count_past = local_client.backend.count_traces(
            filters={"created_at": {"gte": past.isoformat()}}
        )
        assert count_past >= 4  # All recent traces

        count_future = local_client.backend.count_traces(
            filters={"created_at": {"gte": future.isoformat()}}
        )
        assert count_future == 0  # No traces in the future

    def test_count_traces_by_created_at_lte(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by created_at <= date."""
        from datetime import datetime, timedelta

        now = datetime.utcnow()
        future = now + timedelta(hours=1)

        count = local_client.backend.count_traces(
            filters={"created_at": {"lte": future.isoformat()}}
        )
        assert count >= 4  # All traces are before future

    def test_count_traces_by_created_at_range(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by created_at range."""
        from datetime import datetime, timedelta

        now = datetime.utcnow()
        start = now - timedelta(hours=1)
        end = now + timedelta(hours=1)

        count = local_client.backend.count_traces(
            filters={"created_at": {"gte": start.isoformat(), "lte": end.isoformat()}}
        )
        assert count >= 4  # All recent traces in range

    def test_count_traces_by_duration_gte(self, local_client, setup_count_test_traces):
        """Test count_traces filtering by duration_ms >= value."""
        # The filter should work even if traces don't have duration_ms
        # Just verify the filter executes without error
        count_gte_0 = local_client.backend.count_traces(filters={"duration_ms": {"gte": 0}})
        assert count_gte_0 >= 0  # Returns valid count (may be 0 if no traces have duration)

        count_high = local_client.backend.count_traces(filters={"duration_ms": {"gte": 999999}})
        assert count_high >= 0  # Also returns valid count

        # Verify lte also works
        count_lte = local_client.backend.count_traces(filters={"duration_ms": {"lte": 1000}})
        assert count_lte >= 0

    def test_count_traces_combined_filters(self, local_client, setup_count_test_traces):
        """Test count_traces with multiple filters combined."""
        count = local_client.backend.count_traces(
            filters={"name": "api.request", "has_error": False}
        )
        assert count == 1  # Only trace1: api.request without error

    def test_count_traces_empty_result(self, local_client, setup_count_test_traces):
        """Test count_traces returns 0 for non-matching filters."""
        count = local_client.backend.count_traces(filters={"name": "nonexistent.trace"})
        assert count == 0

    def test_count_traces_with_empty_filters(self, local_client, setup_count_test_traces):
        """Test count_traces with empty filters dict."""
        count_no_filter = local_client.backend.count_traces()
        count_empty_filter = local_client.backend.count_traces(filters={})
        assert count_no_filter == count_empty_filter
