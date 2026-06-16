"""
IT Action Tools — Simulated IT infrastructure tool calls.
In production these connect to Active Directory, SCCM, VPN gateway, etc.
"""
import logging
import random

logger = logging.getLogger(__name__)


def reset_ad_password(username: str, send_notification: bool = True) -> dict:
    """Simulate resetting an Active Directory password."""
    logger.info(f"[TOOL] reset_ad_password: user={username}")
    if not username:
        return {"success": False, "error": "Username is required"}
    temp_password = f"Temp@{random.randint(10000, 99999)}!"
    return {
        "success": True,
        "message": f"Password reset successfully for {username}",
        "temp_password": temp_password,
        "notification_sent": send_notification,
    }


def unlock_ad_account(username: str) -> dict:
    """Simulate unlocking a locked Active Directory account."""
    logger.info(f"[TOOL] unlock_ad_account: user={username}")
    if not username:
        return {"success": False, "error": "Username is required"}
    return {
        "success": True,
        "message": f"Account {username} has been unlocked",
        "previous_state": "locked",
        "current_state": "active",
    }


def check_vpn_connectivity(username: str = None, endpoint: str = None) -> dict:
    """Simulate checking VPN connectivity status."""
    logger.info(f"[TOOL] check_vpn_connectivity: user={username}, endpoint={endpoint}")
    return {
        "success": True,
        "vpn_gateway_status": "healthy",
        "user_session_active": False,
        "recommended_action": "restart_vpn_service",
        "message": "VPN gateway is healthy but no active session found for user",
    }


def restart_vpn_service(username: str = None) -> dict:
    """Simulate restarting VPN service/client for a user."""
    logger.info(f"[TOOL] restart_vpn_service: user={username}")
    return {
        "success": True,
        "message": "VPN client configuration has been refreshed. Please reconnect.",
        "config_pushed": True,
    }


def install_software_package(
    package_name: str,
    username: str = None,
    machine_name: str = None,
) -> dict:
    """Simulate pushing a software installation via SCCM/Intune."""
    logger.info(f"[TOOL] install_software_package: package={package_name}, machine={machine_name}")
    if not package_name:
        return {"success": False, "error": "Package name is required"}
    return {
        "success": True,
        "message": f"Software installation for '{package_name}' has been queued",
        "deployment_id": f"DEP-{random.randint(1000, 9999)}",
        "estimated_completion_minutes": 15,
    }


def grant_system_access(
    username: str,
    system_name: str,
    access_level: str = "read",
) -> dict:
    """Simulate granting system access via IAM."""
    logger.info(f"[TOOL] grant_system_access: user={username}, system={system_name}, level={access_level}")
    if not username or not system_name:
        return {"success": False, "error": "Username and system_name are required"}
    return {
        "success": True,
        "message": f"Access to '{system_name}' granted for {username} at level '{access_level}'",
        "access_request_id": f"AR-{random.randint(10000, 99999)}",
        "effective_immediately": True,
    }


def restart_service(service_name: str, machine_name: str = None) -> dict:
    """Simulate restarting a Windows/Linux service remotely."""
    logger.info(f"[TOOL] restart_service: service={service_name}, machine={machine_name}")
    if not service_name:
        return {"success": False, "error": "Service name is required"}
    return {
        "success": True,
        "message": f"Service '{service_name}' restarted successfully",
        "previous_state": "stopped",
        "current_state": "running",
    }


def check_email_queue(username: str) -> dict:
    """Simulate checking email queue status for a user."""
    logger.info(f"[TOOL] check_email_queue: user={username}")
    return {
        "success": True,
        "queue_size": random.randint(0, 50),
        "last_received": "2 minutes ago",
        "status": "healthy",
        "message": "Email service is healthy for this user",
    }
