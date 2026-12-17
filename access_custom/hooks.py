app_name = "access_custom"
app_title = "Access Custom"
app_publisher = "Charan"
app_description = "Customizations for Access Health"
app_email = "maildcharansai@gmail.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
#   {
#       "name": "access_custom",
#       "logo": "/assets/access_custom/logo.png",
#       "title": "Access Custom",
#       "route": "/access_custom",
#       "has_permission": "access_custom.api.permission.has_app_permission"
#   }
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/access_custom/css/access_custom.css"
app_include_js = "/assets/access_custom/js/access_custom.js?v=20261217_120200"

# include js, css files in header of web template
# web_include_css = "/assets/access_custom/css/access_custom.css"
# web_include_js = "/assets/access_custom/js/access_custom.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "access_custom/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "access_custom/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
#   "Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
#   "methods": "access_custom.utils.jinja_methods",
#   "filters": "access_custom.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "access_custom.install.before_install"
# after_install = "access_custom.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "access_custom.uninstall.before_uninstall"
# after_uninstall = "access_custom.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "access_custom.utils.before_app_install"
# after_app_install = "access_custom.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "access_custom.utils.before_app_uninstall"
# after_app_uninstall = "access_custom.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "access_custom.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
    "Test Customer Contract": "access_custom.contract_lifecycle.get_contract_permission_query_conditions",
    "Contract Amendment": "access_custom.contract_lifecycle.get_contract_permission_query_conditions",
    "Contract On Hold": "access_custom.contract_lifecycle.get_contract_permission_query_conditions",
    "Contract Termination": "access_custom.contract_lifecycle.get_contract_permission_query_conditions",
    "Contract Closure": "access_custom.contract_lifecycle.get_contract_permission_query_conditions",
    "Contract Resume": "access_custom.contract_lifecycle.get_contract_permission_query_conditions",
}

has_permission = {
    "Test Customer Contract": "access_custom.contract_lifecycle.has_contract_permission",
    "Contract Amendment": "access_custom.contract_lifecycle.has_contract_permission",
    "Contract On Hold": "access_custom.contract_lifecycle.has_contract_permission",
    "Contract Termination": "access_custom.contract_lifecycle.has_contract_permission",
    "Contract Closure": "access_custom.contract_lifecycle.has_contract_permission",
    "Contract Resume": "access_custom.contract_lifecycle.has_contract_permission",
}

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
#   "ToDo": "custom_app.overrides.CustomToDo"
# }
override_doctype_class = {
    "Company": "access_custom.overrides.company.CustomCompany",
    "Appraisal Cycle": "access_custom.overrides.appraisal_cycle.CustomAppraisalCycle",
    "Report": "access_custom.overrides.report.CustomReport",
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
    "Appraisal": {
        "validate": "access_custom.contract_lifecycle.validate_appraisal_midterm_prerequisite",
        "on_update": "access_custom.overrides.appraisal_cycle.sync_appraisal_status_to_cycle",
        "on_trash": "access_custom.overrides.appraisal_cycle.sync_appraisal_status_to_cycle",
    },
    "Customer": {
        "validate": "access_custom.contract_lifecycle.validate_customer_status_and_inactivation",
    },
    "User": {
        "validate": "access_custom.overrides.user.validate_system_manager_role_assignment",
    },
    "Employee": {
        "validate": [
            "access_custom.overrides.user.validate_employee_role_assignment",
            "access_custom.employee_contract_validation.validate_employee_contract_uniqueness",
        ],
    },
    "Test Customer Contract": {
        "validate": "access_custom.contract_lifecycle.validate_stage_approver_authorization",
        "on_update": "access_custom.contract_lifecycle.sync_contract_assignment",
        "on_trash": "access_custom.contract_lifecycle.on_contract_trash",
    },
    "Contract Amendment": {
        "validate": "access_custom.contract_lifecycle.validate_stage_approver_authorization",
        "on_update": "access_custom.contract_lifecycle.sync_contract_assignment",
        "on_trash": "access_custom.contract_lifecycle.on_contract_trash",
    },
    "Contract On Hold": {
        "validate": "access_custom.contract_lifecycle.validate_stage_approver_authorization",
        "on_update": "access_custom.contract_lifecycle.sync_contract_assignment",
        "on_trash": "access_custom.contract_lifecycle.on_contract_trash",
    },
    "Contract Termination": {
        "validate": "access_custom.contract_lifecycle.validate_stage_approver_authorization",
        "on_update": "access_custom.contract_lifecycle.sync_contract_assignment",
        "on_trash": "access_custom.contract_lifecycle.on_contract_trash",
    },
    "Contract Closure": {
        "validate": "access_custom.contract_lifecycle.validate_stage_approver_authorization",
        "on_update": "access_custom.contract_lifecycle.sync_contract_assignment",
        "on_trash": "access_custom.contract_lifecycle.on_contract_trash",
    },
    "Contract Resume": {
        "validate": "access_custom.contract_lifecycle.validate_stage_approver_authorization",
        "on_update": "access_custom.contract_lifecycle.sync_contract_assignment",
        "on_trash": "access_custom.contract_lifecycle.on_contract_trash",
    },
}

# Scheduled Tasks
# ---------------

scheduler_events = {
    "daily": [
        "access_custom.access_custom.doctype.consultant_contract.consultant_contract.check_and_mark_expired_contracts",
        "access_custom.auto_renew_leaves.auto_renew_annual_leave_policy",
    ]
}

# Testing
# -------

# before_tests = "access_custom.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
    "frappe.model.workflow.get_transitions": "access_custom.contract_lifecycle.custom_get_transitions",
    "frappe.model.workflow.apply_workflow": "access_custom.contract_lifecycle.custom_apply_workflow",
    "frappe.desk.query_report.get_script": "access_custom.overrides.report.custom_get_script",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
#   "Task": "access_custom.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
override_doctype_dashboards = {
    "Employee": "access_custom.contract_lifecycle.get_employee_dashboard_data"
}

auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["access_custom.utils.before_request"]
# after_request = ["access_custom.utils.after_request"]

# Job Events
# ----------
# before_job = ["access_custom.utils.before_job"]
# after_job = ["access_custom.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
#   {
#       "doctype": "{doctype_1}",
#       "filter_by": "{filter_by}",
#       "redact_fields": ["{field_1}", "{field_2}"],
#       "partial": 1,
#   },
#   {
#       "doctype": "{doctype_2}",
#       "filter_by": "{filter_by}",
#       "partial": 1,
#   },
#   {
#       "doctype": "{doctype_3}",
#       "strict": False,
#   },
#   {
#       "doctype": "{doctype_4}"
#   }
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
#   "access_custom.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
#   "Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

fixtures = [
    # Customizations & Scripts
    {"dt": "Role", "filters": [["name", "in", ["Line Manager", "CRM Manager", "Access to Employee CV", "CEO Approver", "Contract Manager", "Employee Self Service", "Finance Approver", "HR Approver", "Lead Approver", "Legal Approver", "Reporting Manager", "Team Lead"]]]},
    "Role Profile",
    "Module Profile",
    {"dt": "DocType", "filters": [["module", "=", "Access Custom"], ["custom", "=", 1]]},
    "Custom Field",
    "Property Setter",
    "Client Script",
    "Server Script",
    "Custom DocPerm",
    "Amendment Type",

    # UI & Global Settings
    "Website Settings",
    "Navbar Settings",
    {"dt": "Web Form", "filters": [["name", "=", "job-application"]]},

    # Workflows & Rules
    "Workflow",
    "Workflow State",
    "Workflow Action Master",

    # Notifications & Email Configuration
    {"dt": "Notification", "filters": [["is_standard", "=", 0]]},

    # Portal HTML Blocks (Company Policy records excluded to avoid test data)
    "Custom HTML Block",

    # Leave Management Setup (only the 30 active country Leave Types + comp. off)
    {"dt": "Leave Type", "filters": [["name", "in", ["Annual Leave (AL) - Dubai", "Annual Leave (AL) - Egypt", "Annual Leave (AL) - Singapore", "Bereavement Leave (BL) - Dubai", "Bereavement Leave (BL) - India", "Bereavement Leave (BL) - Singapore", "Bereavement Leave (BL) - US", "Casual Leave (CL) - Egypt", "Childcare Leave (CL) - Singapore", "Earned Leave (EL) - India", "Earned Leave (EL) - US", "Extended Childcare Leave (ECL) - Singapore", "Maternity Leave (ML) - Dubai", "Maternity Leave (ML) - Egypt", "Maternity Leave (ML) - India", "Maternity Leave (ML) - Singapore", "Maternity Leave (ML) - US", "Paternity Leave (PAL) - Dubai", "Paternity Leave (PAL) - India", "Paternity Leave (PAL) - Singapore", "Paternity Leave (PAL) - US", "Personal Leave (PL) - India", "Personal Leave (PL) - Singapore", "Personal Leave (PL) - US", "Sick Leave (SL) - Dubai", "Sick Leave (SL) - Egypt", "Sick Leave (SL) - India", "Sick Leave (SL) - Singapore", "Sick Leave (SL) - US", "comp. off"]]]},
    "Email Template",

    # Contract & Extension Templates & Print Formats
    {"dt": "Print Format", "filters": [["doc_type", "in", ["Consultant Contract", "Consultant Contract Extension", "Employment Contract", "Employment Contract Extension"]]]},
    {"dt": "Contract Template"},
]


app_include_css = "/assets/access_custom/css/style.css?v=20261030_1615"
web_include_css = "/assets/access_custom/css/web_style.css"
app_logo_url = "/assets/access_custom/images/logo.png"

extend_bootinfo = ["access_custom.overrides.boot.extend_bootinfo"]

after_migrate = ["access_custom.patches.setup_standard_overrides.execute"]
