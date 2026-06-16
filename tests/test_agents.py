"""
Integration tests for the full agent pipeline.
Run: pytest tests/ -v
"""
import pytest
import json
from pathlib import Path
from unittest.mock import patch, MagicMock



# Test Classification Agent

class TestClassificationAgent:
    """Tests for the Classification (Perceive) agent."""

    def _mock_llm_response(self, category, priority):
        mock_resp = MagicMock()
        mock_resp.content = json.dumps({
            "intent": f"User needs {category} help",
            "category": category,
            "priority": priority,
            "urgency": "medium",
            "affected_system": "Active Directory",
            "user_impact": "single",
            "entities": {"username": "ajaykumar"},
            "is_duplicate": False,
        })
        return mock_resp

    @patch("agents.classification_agent.get_llm")
    def test_password_reset_classification(self, mock_get_llm):
        from agents.classification_agent import classification_agent

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = self._mock_llm_response("password_reset", "medium")
        mock_get_llm.return_value = mock_llm

        state = {
            "ticket_id": "TKT-TEST001",
            "raw_message": "I forgot my password, username is ajaykumar",
            "user_id": "emp-001",
        }

        result = classification_agent(state)

        assert result["category"] == "password_reset"
        assert result["priority"] == "medium"
        assert "intent" in result
        assert len(result["reasoning_trace"]) > 0

    @patch("agents.classification_agent.get_llm")
    def test_critical_priority_detection(self, mock_get_llm):
        from agents.classification_agent import classification_agent

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = self._mock_llm_response("access_request", "critical")
        mock_get_llm.return_value = mock_llm

        state = {
            "ticket_id": "TKT-TEST002",
            "raw_message": "URGENT: Entire company cannot access Salesforce!",
            "user_id": "emp-cto",
        }

        result = classification_agent(state)
        assert result["priority"] == "critical"



# Test Planning Agent


class TestPlanningAgent:
    """Tests for the Planning agent."""

    @patch("agents.planning_agent.search_knowledge_base")
    @patch("agents.planning_agent.get_llm")
    def test_high_confidence_auto_resolve(self, mock_get_llm, mock_kb):
        from agents.planning_agent import planning_agent

        mock_kb.return_value = [{
            "article_id": "password_reset",
            "content": "Reset password via ADUC...",
            "title": "Password Reset Guide",
        }]

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=json.dumps({
            "steps": ["Verify user", "Reset password in AD", "Notify user"],
            "required_tools": ["reset_ad_password"],
            "confidence_score": 0.92,
            "auto_resolve": True,
            "rationale": "KB article fully covers this case",
            "estimated_resolution_minutes": 3,
        }))
        mock_get_llm.return_value = mock_llm

        state = {
            "ticket_id": "TKT-TEST003",
            "raw_message": "Reset my password",
            "user_id": "emp-001",
            "category": "password_reset",
            "priority": "medium",
            "intent": "Password reset",
            "entities": {"username": "jsmith"},
            "affected_system": "Active Directory",
            "user_impact": "single",
        }

        result = planning_agent(state)

        assert result["confidence_score"] >= 0.75
        assert result["auto_resolve"] is True
        assert len(result["resolution_plan"]) > 0

    @patch("agents.planning_agent.search_knowledge_base")
    @patch("agents.planning_agent.get_llm")
    def test_low_confidence_escalation(self, mock_get_llm, mock_kb):
        from agents.planning_agent import planning_agent

        mock_kb.return_value = []  # No KB articles found

        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content=json.dumps({
            "steps": ["Investigate hardware"],
            "required_tools": [],
            "confidence_score": 0.30,
            "auto_resolve": False,
            "rationale": "No KB articles, complex hardware issue",
            "estimated_resolution_minutes": 60,
        }))
        mock_get_llm.return_value = mock_llm

        state = {
            "ticket_id": "TKT-TEST004",
            "raw_message": "Blue screen of death with error 0x0000007E",
            "user_id": "emp-001",
            "category": "hardware_issue",
            "priority": "high",
            "intent": "Fix BSOD",
            "entities": {},
            "affected_system": "Windows",
            "user_impact": "single",
        }

        result = planning_agent(state)
        assert result["confidence_score"] < 0.75
        assert result["auto_resolve"] is False



# Test IT Tools


class TestITTools:
    """Tests for IT action tools."""

    def test_reset_ad_password_success(self):
        from tools.it_tools import reset_ad_password
        result = reset_ad_password(username="ajaykumar")
        assert result["success"] is True
        assert "temp_password" in result

    def test_reset_ad_password_no_username(self):
        from tools.it_tools import reset_ad_password
        result = reset_ad_password(username="")
        assert result["success"] is False

    def test_unlock_ad_account(self):
        from tools.it_tools import unlock_ad_account
        result = unlock_ad_account(username="ajaykumar")
        assert result["success"] is True
        assert result["current_state"] == "active"

    def test_check_vpn_connectivity(self):
        from tools.it_tools import check_vpn_connectivity
        result = check_vpn_connectivity(username="ajaykumar")
        assert result["success"] is True
        assert "vpn_gateway_status" in result

    def test_grant_system_access(self):
        from tools.it_tools import grant_system_access
        result = grant_system_access(
            username="ajaykumar",
            system_name="SharePoint",
            access_level="read",
        )
        assert result["success"] is True

    def test_grant_system_access_missing_params(self):
        from tools.it_tools import grant_system_access
        result = grant_system_access(username="", system_name="")
        assert result["success"] is False



# Test ITSM Tools


class TestISMTools:
    """Tests for ITSM integration tools."""

    def test_create_and_retrieve_ticket(self):
        from tools.itsm_tools import create_ticket, get_ticket
        result = create_ticket("TKT-PYTEST001", "emp-test", "Test message")
        assert result["success"] is True

        get_result = get_ticket("TKT-PYTEST001")
        assert get_result["success"] is True
        assert get_result["ticket"]["user_id"] == "emp-test"

    def test_update_ticket_status(self):
        from tools.itsm_tools import create_ticket, update_ticket_status, get_ticket
        create_ticket("TKT-PYTEST002", "emp-test", "Test message")
        update_result = update_ticket_status("TKT-PYTEST002", "resolved", "Fixed via KB")
        assert update_result["success"] is True

        ticket = get_ticket("TKT-PYTEST002")["ticket"]
        assert ticket["status"] == "resolved"

    def test_get_nonexistent_ticket(self):
        from tools.itsm_tools import get_ticket
        result = get_ticket("TKT-DOESNOTEXIST")
        assert result["success"] is False



# Test Orchestrator Routing

class TestOrchestratorRouting:
    """Tests for LangGraph conditional edge routing logic."""

    def test_route_duplicate_ticket(self):
        from workflows.helpdesk_workflow import route_after_classification
        state = {"ticket_id": "TKT-001", "is_duplicate": True, "duplicate_of": "TKT-000"}
        assert route_after_classification(state) == "close_duplicate"

    def test_route_to_planning(self):
        from workflows.helpdesk_workflow import route_after_classification
        state = {"ticket_id": "TKT-001", "is_duplicate": False}
        assert route_after_classification(state) == "planning"

    def test_route_high_confidence_to_action(self):
        from workflows.helpdesk_workflow import route_after_planning
        state = {"confidence_score": 0.92, "auto_resolve": True, "error": None}
        assert route_after_planning(state) == "action"

    def test_route_low_confidence_to_escalation(self):
        from workflows.helpdesk_workflow import route_after_planning
        state = {"confidence_score": 0.30, "auto_resolve": False, "error": None}
        assert route_after_planning(state) == "escalation"

    def test_route_success_to_reflection(self):
        from workflows.helpdesk_workflow import route_after_action
        state = {"resolution_outcome": "success", "retry_count": 0}
        assert route_after_action(state) == "reflection"

    def test_route_failed_with_retries_to_planning(self):
        from workflows.helpdesk_workflow import route_after_action
        state = {"resolution_outcome": "failed", "retry_count": 1}
        assert route_after_action(state) == "planning"

    def test_route_failed_max_retries_to_escalation(self):
        from workflows.helpdesk_workflow import route_after_action
        state = {"resolution_outcome": "failed", "retry_count": 3}
        assert route_after_action(state) == "escalation"
