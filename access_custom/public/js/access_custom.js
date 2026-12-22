// ============================================================
// ACCESS CUSTOM: Global Child Table Row Dedicated Scrollbar
// ============================================================
(function () {
	// 1. Inject global styling for all child tables across all modules using pure DOM
	function injectGlobalGridStyle() {
		var existing = document.getElementById("global-child-table-scrollbar-style");
		if (existing) {
			existing.remove();
		}
		var style = document.createElement("style");
		style.id = "global-child-table-scrollbar-style";
		style.textContent = `
            /* Hide closed grid rows so they do not show borders or phantom scrollbars */
            .grid-row:not(.grid-row-open) .form-in-grid {
                display: none !important;
                height: 0 !important;
                overflow: hidden !important;
                border: none !important;
                box-shadow: none !important;
            }

            /* Dedicated Access Green card styling and permanent scrollbar on open child table row editor */
            .grid-row-open .form-in-grid,
            .form-in-grid:not([style*="display: none"]) {
                background: #ffffff !important;
                border: 1.5px solid #00B800 !important;
                border-radius: 8px !important;
                box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15) !important;
                max-height: 420px !important;
                overflow-y: scroll !important;
                overflow-x: hidden !important;
                scrollbar-width: thin !important;
                scrollbar-color: #00B800 #f1f5f9 !important;
            }

            .form-in-grid::-webkit-scrollbar {
                width: 9px !important;
                display: block !important;
            }

            .form-in-grid::-webkit-scrollbar-thumb {
                background-color: #00B800 !important;
                border-radius: 5px !important;
            }

            .form-in-grid::-webkit-scrollbar-thumb:hover {
                background-color: #007A00 !important;
            }

            .form-in-grid::-webkit-scrollbar-track {
                background-color: #f1f5f9 !important;
                border-radius: 5px !important;
            }

            .form-in-grid .grid-form-heading {
                position: sticky !important;
                top: 0 !important;
                background: #ffffff !important;
                z-index: 10 !important;
                border-bottom: 1px solid #e2e8f0 !important;
            }

            #freeze,
            #freeze.grid-form,
            #freeze.dark.grid-form {
                display: none !important;
                pointer-events: none !important;
                opacity: 0 !important;
            }
        `;
		(document.head || document.documentElement).appendChild(style);
	}

	// 2. Intercept frappe.dom.freeze to disable backdrop for grid forms
	function patchGridFreeze() {
		if (typeof frappe === "undefined" || !frappe.dom) return;

		if (!frappe.dom._original_freeze) {
			frappe.dom._original_freeze = frappe.dom.freeze;
			frappe.dom.freeze = function (msg, css_class) {
				if (
					css_class &&
					(css_class.indexOf("grid-form") !== -1 ||
						css_class.indexOf("dark grid-form") !== -1)
				) {
					// Do not show backdrop overlay for child table editing
					// This permanently prevents window scroll clicks from closing the popup
					return;
				}
				return frappe.dom._original_freeze.apply(this, arguments);
			};
		}

		if (!frappe.dom._original_unfreeze) {
			frappe.dom._original_unfreeze = frappe.dom.unfreeze;
			frappe.dom.unfreeze = function () {
				if (!frappe.dom.freeze_count || frappe.dom.freeze_count <= 0) {
					return;
				}
				return frappe.dom._original_unfreeze.apply(this, arguments);
			};
		}

		// Neutralize any click/mousedown on #freeze when grid row is open
		$(document).off("click.prevent_grid_close mousedown.prevent_grid_close", "#freeze");
		$(document).on(
			"click.prevent_grid_close mousedown.prevent_grid_close",
			"#freeze",
			function (e) {
				if (typeof cur_frm !== "undefined" && cur_frm && cur_frm.cur_grid) {
					e.stopImmediatePropagation();
					e.preventDefault();
					return false;
				}
			}
		);
	}

	injectGlobalGridStyle();
	patchGridFreeze();

	if (document.readyState === "loading") {
		document.addEventListener("DOMContentLoaded", function () {
			injectGlobalGridStyle();
			patchGridFreeze();
		});
	}

	function applyGridScrollbar() {
		injectGlobalGridStyle();
		patchGridFreeze();
		$(".grid-row-open .form-in-grid").each(function () {
			var $card = $(this);
			if ($card.css("overflow-y") !== "scroll" || $card.css("max-height") !== "420px") {
				$card.css({
					border: "1.5px solid #00B800",
					"max-height": "420px",
					"overflow-y": "scroll",
					"overflow-x": "hidden",
				});
			}
		});
	}

	$(document).on(
		"click",
		".grid-row, .grid-add-row, .grid-append-row, .grid-duplicate-row, .grid-insert-row, .btn-open-row",
		function () {
			setTimeout(applyGridScrollbar, 50);
			setTimeout(applyGridScrollbar, 200);
		}
	);

	$(document).on("page-change", function () {
		injectGlobalGridStyle();
		patchGridFreeze();
		setTimeout(applyGridScrollbar, 100);
	});

	setInterval(applyGridScrollbar, 300);
})();

// Ensure child table row close button stays visible even in completed/read-only documents,
// and enforce that completed/read-only documents ONLY show the ✕ button (no edit buttons).
function enforceReadOnlyGridToolbar() {
	if (typeof cur_frm === "undefined" || !cur_frm) return;

	var is_doc_readonly =
		(cur_frm.doc && cur_frm.doc.docstatus !== 0) ||
		(cur_frm.is_read_only && cur_frm.is_read_only());

	$(".grid-row-open").each(function () {
		var $row = $(this);
		var is_grid_readonly = is_doc_readonly;

		if (cur_frm.cur_grid && cur_frm.cur_grid.grid && !cur_frm.cur_grid.grid.is_editable()) {
			is_grid_readonly = true;
		}

		if (is_grid_readonly) {
			$row.addClass("grid-readonly-row");
			$row.find(
				".grid-move-row, .grid-duplicate-row, .grid-insert-row, .grid-insert-row-below, .grid-delete-row, .grid-append-row"
			).hide();
			$row.find(".row-actions, .grid-collapse-row").show();
		}
	});
}

function patchGridRowForm() {
	if (
		typeof frappe !== "undefined" &&
		frappe.ui &&
		frappe.ui.form &&
		frappe.ui.form.GridRowForm
	) {
		if (!frappe.ui.form.GridRowForm.prototype._patched_collapse) {
			frappe.ui.form.GridRowForm.prototype._patched_collapse = true;
			frappe.ui.form.GridRowForm.prototype.toggle_add_delete_button_display = function (
				$parent
			) {
				let is_editable = this.row.grid.is_editable();
				$parent
				.find(
					".grid-move-row, .grid-duplicate-row, .grid-insert-row, .grid-insert-row-below, .grid-delete-row, .grid-append-row"
				)
				.toggle(is_editable);
				$parent.find(".row-actions, .grid-collapse-row").show();
			};
		}
	}
	enforceReadOnlyGridToolbar();
}

patchGridRowForm();
$(document).on("app_ready page-change", patchGridRowForm);
$(document).on(
	"click",
	".grid-row, .grid-add-row, .grid-append-row, .grid-duplicate-row, .grid-insert-row, .btn-open-row",
	function () {
		setTimeout(enforceReadOnlyGridToolbar, 50);
		setTimeout(enforceReadOnlyGridToolbar, 200);
	}
);
setInterval(patchGridRowForm, 300);


// ============================================================
// ACCESS CUSTOM: Hide Deprecated Standard ERPNext Contract
// ============================================================
(function () {
	function isStandardContract(item) {
		if (!item) return false;
		if (item.match === "Contract") return true;
		if (item.value === "Contract List" || item.value === "New Contract" || item.value === "Contract") return true;
		if (item.label === "Contract List" || item.label === "New Contract" || item.label === "Contract") return true;
		if (Array.isArray(item.route)) {
			if ((item.route[0] === "List" || item.route[0] === "Form") && item.route[1] === "Contract") {
				return true;
			}
		}
		if (typeof item.route === "string") {
			if (item.route === "List/Contract" || item.route === "Form/Contract" || item.route.startsWith("List/Contract/") || item.route.startsWith("Form/Contract/")) {
				return true;
			}
		}
		return false;
	}

	function purgeStandardContract() {
		// 1. Purge from bootinfo permissions
		if (window.frappe && frappe.boot && frappe.boot.user) {
			["can_read", "can_search", "can_create", "can_write", "can_cancel", "can_delete"].forEach(function (k) {
				if (Array.isArray(frappe.boot.user[k])) {
					frappe.boot.user[k] = frappe.boot.user[k].filter(function (dt) {
						return dt !== "Contract";
					});
				}
			});

			if (frappe.boot.user.all_reports) {
				Object.keys(frappe.boot.user.all_reports).forEach(function (rep) {
					if (frappe.boot.user.all_reports[rep] && frappe.boot.user.all_reports[rep].ref_doctype === "Contract") {
						delete frappe.boot.user.all_reports[rep];
					}
				});
			}
		}

		// 2. Patch frappe.search.utils
		if (window.frappe && frappe.search && frappe.search.utils) {
			if (!frappe.search.utils._std_contract_patched) {
				frappe.search.utils._std_contract_patched = true;

				var orig_get_doctypes = frappe.search.utils.get_doctypes;
				frappe.search.utils.get_doctypes = function () {
					var results = orig_get_doctypes.apply(this, arguments);
					return results.filter(function (r) {
						return !isStandardContract(r);
					});
				};

				var orig_get_creatables = frappe.search.utils.get_creatables;
				frappe.search.utils.get_creatables = function () {
					var results = orig_get_creatables.apply(this, arguments);
					return results.filter(function (r) {
						return !isStandardContract(r);
					});
				};
			}

			// Clean recent searches
			if (Array.isArray(frappe.search.utils.recent)) {
				frappe.search.utils.recent = frappe.search.utils.recent.filter(function (item) {
					var r = Array.isArray(item) ? item[0] : item;
					if (typeof r === "string") {
						return r !== "List/Contract" && r !== "Form/Contract" && !r.startsWith("List/Contract/") && !r.startsWith("Form/Contract/");
					}
					return true;
				});
			}
		}

		// 3. Patch AwesomeBar deduplicate
		if (window.frappe && frappe.search && frappe.search.AwesomeBar && !frappe.search.AwesomeBar._std_contract_patched) {
			frappe.search.AwesomeBar._std_contract_patched = true;

			var orig_deduplicate = frappe.search.AwesomeBar.prototype.deduplicate;
			frappe.search.AwesomeBar.prototype.deduplicate = function (options) {
				var results = orig_deduplicate.apply(this, arguments);
				return results.filter(function (item) {
					return !isStandardContract(item);
				});
			};
		}

		// 4. Intercept direct route /app/contract navigation
		if (window.frappe && frappe.router && !frappe.router._std_contract_redirect_patched) {
			frappe.router._std_contract_redirect_patched = true;
			frappe.router.on("change", function () {
				var route = frappe.get_route ? frappe.get_route() : [];
				if (route && (route[0] === "List" || route[0] === "Form") && route[1] === "Contract") {
					frappe.show_alert({
						message: __("The default Contract is deprecated. Redirecting to Contract Management..."),
						indicator: "orange"
					}, 4);
					frappe.set_route("Workspaces", "Contract Mgmt");
				}
			});
		}
	}

	purgeStandardContract();
	$(document).on("app_ready page-change", purgeStandardContract);
	setTimeout(purgeStandardContract, 100);
	setTimeout(purgeStandardContract, 500);
	setTimeout(purgeStandardContract, 1500);
	setInterval(purgeStandardContract, 3000);
})();

// ============================================================
// ACCESS CUSTOM: Auto-select Employment Contract Print Template
// ============================================================
(function() {
    function autoSelectEmploymentContractPrintFormat() {
        var route = frappe.get_route ? frappe.get_route() : [];
        if (!route || route[0] !== "print" || !route[2]) return;
        if (route[1] !== "Employment Contract" && route[1] !== "Employment Contract Extension" && route[1] !== "Consultant Contract Extension") return;

        var docname = route.slice(2).join("/");
        var routeKey = route[1] + "::" + docname;
        var $sidebar = $('.print-preview-sidebar');
        var $selector = $sidebar.find('[data-fieldname="print_format"] input, select[data-fieldname="print_format"]');

        if ($selector.length) {
            if ($selector.data("ecAutoAppliedKey") === routeKey) return;
            var cur_val = $selector.val();
            if (!cur_val || cur_val === "Standard" || cur_val === "AQH Employment Contract Template" || $selector.data("ecAutoAppliedKey") !== routeKey) {
                if (route[1] === "Consultant Contract Extension") {
                    frappe.db.get_value("Consultant Contract Extension", docname, ["contract_template", "organization"]).then(function(r) {
                        if (r && r.message) {
                            var fmt = r.message.contract_template;
                            if (!fmt && r.message.organization) {
                                var org = (r.message.organization || "").toLowerCase();
                                if (org.indexOf("affordable quality health") !== -1 || org.indexOf("aqh") !== -1) {
                                    fmt = "AQH Consultant Contract Extension Template";
                                } else if (org.indexOf("quality") !== -1 || org.indexOf("qha") !== -1) {
                                    fmt = "QHA Consultant Contract Extension Template";
                                } else if (org.indexOf("usa") !== -1) {
                                    fmt = "AHI USA Consultant Contract Extension Template";
                                } else if (org.indexOf("mena") !== -1) {
                                    fmt = "AHI MENA Consultant Contract Extension Template";
                                }
                            }
                            $selector.data("ecAutoAppliedKey", routeKey);
                            if (fmt && $selector.val() !== fmt) {
                                $selector.val(fmt).trigger("change");
                            }
                        }
                    });
                    return;
                }

                if (route[1] === "Employment Contract Extension") {
                    frappe.db.get_value("Employment Contract Extension", docname, ["contract_template", "organization"]).then(function(r) {
                        if (r && r.message) {
                            var fmt = r.message.contract_template;
                            if (!fmt && r.message.organization) {
                                var org = (r.message.organization || "").toLowerCase();
                                if (org.indexOf("liaison") !== -1 || org.indexOf("-lo") !== -1) {
                                    fmt = "AHI LO Employment Contract Extension Template";
                                } else if (org.indexOf("affordable quality health") !== -1 || org.indexOf("aqh") !== -1) {
                                    fmt = "AQH Employment Contract Extension Template";
                                } else if (org.indexOf("usa") !== -1) {
                                    fmt = "AHI USA Employment Contract Extension Template";
                                } else if (org.indexOf("sea") !== -1 || org.indexOf("southeast asia") !== -1) {
                                    fmt = "AHI SEA Employment Contract Extension Template";
                                } else if (org.indexOf("mena") !== -1) {
                                    fmt = "AHI MENA Employment Contract Extension Template";
                                } else if (org.indexOf("quality") !== -1 || org.indexOf("qha") !== -1) {
                                    fmt = "QHA Employment Contract Extension Template";
                                }
                            }
                            $selector.data("ecAutoAppliedKey", routeKey);
                            if (fmt && $selector.val() !== fmt) {
                                $selector.val(fmt).trigger("change");
                            }
                        }
                    });
                    return;
                }

                frappe.db.get_value("Employment Contract", docname, ["contract_template", "requesting_organization"]).then(function(r) {
                    if (r && r.message) {
                        var fmt = r.message.contract_template;
                        if (!fmt && r.message.requesting_organization) {
                            var org = (r.message.requesting_organization || "").toLowerCase();
                            if (org.indexOf("quality") !== -1 || org.indexOf("qha") !== -1) {
                                fmt = "QHA Employment Contract Template";
                            } else if (org.indexOf("liaison") !== -1 || org.indexOf("-lo") !== -1) {
                                fmt = "AHI LO Employment Contract Template";
                            } else if (org.indexOf("sea") !== -1 || org.indexOf("southeast") !== -1) {
                                fmt = "AHI SEA Employment Contract Template";
                            } else if (org.indexOf("usa") !== -1 || org.indexOf("united") !== -1) {
                                fmt = "AHI USA Employment Contract Template";
                            } else {
                                fmt = "AQH Employment Contract Template";
                            }
                        }
                        fmt = fmt || "AQH Employment Contract Template";
                        $selector.data("ecAutoAppliedKey", routeKey);
                        if ($selector.val() !== fmt) {
                            $selector.val(fmt).trigger("change");
                        }
                    }
                });
            }
        }
    }

    $(document).on("app_ready page-change route-change", function() {
        setTimeout(autoSelectEmploymentContractPrintFormat, 100);
        setTimeout(autoSelectEmploymentContractPrintFormat, 400);
        setTimeout(autoSelectEmploymentContractPrintFormat, 1000);
    });
})();

// ============================================================

// ============================================================
// ACCESS CUSTOM: Workspace Breadcrumb Overrides (Contract Mgmt & Library)
// ============================================================
(function () {
    const WORKSPACE_MAP = {
        "Employment Contract": "Contract Mgmt",
        "Employment Contract Extension": "Contract Mgmt",
        "Consultant Contract": "Contract Mgmt",
        "Test Customer Contract": "Contract Mgmt",
        "Customer Contract": "Contract Mgmt",
        "Consultant Master": "Contract Mgmt",
        "Consultant Contract Extension": "Contract Mgmt",
        "Consultant Contract Amendment": "Contract Mgmt",
        "Consultant Contract Termination": "Contract Mgmt",
        "Video Library Item": "Library",
        "Employee Video Progress": "Library"
    };

    function patchBreadcrumbs() {
        if (typeof frappe === "undefined" || !frappe.breadcrumbs) return;

        if (!frappe.breadcrumbs._custom_workspace_mapped) {
            frappe.breadcrumbs._custom_workspace_mapped = true;

            const orig_set_workspace = frappe.breadcrumbs.set_workspace;
            frappe.breadcrumbs.set_workspace = function (breadcrumbs) {
                if (breadcrumbs && breadcrumbs.doctype && WORKSPACE_MAP[breadcrumbs.doctype]) {
                    breadcrumbs.workspace = WORKSPACE_MAP[breadcrumbs.doctype];
                    return;
                }
                return orig_set_workspace.apply(this, arguments);
            };
        }
    }

    patchBreadcrumbs();
    $(document).on("app_ready page-change route-change", patchBreadcrumbs);
})();

// ============================================================
// ACCESS CUSTOM: Library Workspace Shortcut Visibility
// ============================================================
(function () {
    function isLibraryWorkspace() {
        var route = typeof frappe !== "undefined" && frappe.get_route ? frappe.get_route() : [];
        if (route && route[0] === "Workspaces" && route[1] === "Library") {
            return true;
        }
        return window.location && window.location.pathname && window.location.pathname.toLowerCase().indexOf("/app/library") !== -1;
    }

    function applyLibraryShortcutVisibility() {
        if (typeof frappe === "undefined" || !frappe.user || !frappe.session) return;

        var styleId = "access-library-shortcut-visibility-style";
        var existingStyle = document.getElementById(styleId);

        if (!isLibraryWorkspace()) {
            if (existingStyle) existingStyle.remove();
            return;
        }

        var isCrmManager = (
            frappe.session.user === "Administrator" ||
            frappe.user.has_role("CRM Manager")
        );
        var isTrackerViewer = isCrmManager;

        var cssRules = [];
        if (!isCrmManager) {
            cssRules.push(
                '.codex-editor .ce-block:has([shortcut_name="Video Library Item"]), ' +
                '.codex-editor .ce-block:has([aria-label="Video Library Item"]) { display: none !important; }'
            );
        }
        if (!isTrackerViewer) {
            cssRules.push(
                '.codex-editor .ce-block:has([shortcut_name="Video Progress Tracker"]), ' +
                '.codex-editor .ce-block:has([aria-label="Video Progress Tracker"]) { display: none !important; }'
            );
        }
        if (!isCrmManager && !isTrackerViewer) {
            cssRules.push('.codex-editor .ce-block:has(.spacer) { display: none !important; }');
        }

        if (cssRules.length) {
            if (!existingStyle) {
                existingStyle = document.createElement("style");
                existingStyle.id = styleId;
                (document.head || document.documentElement).appendChild(existingStyle);
            }
            existingStyle.textContent = cssRules.join("\n");
        } else if (existingStyle) {
            existingStyle.remove();
        }

        // Also enforce directly via DOM (fallback & spacer cleanup)
        var $container = $(".codex-editor");
        if ($container.length) {
            $container.find('[shortcut_name="Video Library Item"], [aria-label="Video Library Item"]').each(function () {
                $(this).closest(".ce-block").toggle(isCrmManager);
            });
            $container.find('[shortcut_name="Video Progress Tracker"], [aria-label="Video Progress Tracker"]').each(function () {
                $(this).closest(".ce-block").toggle(isTrackerViewer);
            });
            if (!isCrmManager && !isTrackerViewer) {
                $container.find(".spacer").closest(".ce-block").hide();
            }
        }
    }

    applyLibraryShortcutVisibility();
    $(document).on("app_ready page-change route-change", function () {
        applyLibraryShortcutVisibility();
        setTimeout(applyLibraryShortcutVisibility, 80);
        setTimeout(applyLibraryShortcutVisibility, 300);
        setTimeout(applyLibraryShortcutVisibility, 800);
        setTimeout(applyLibraryShortcutVisibility, 1500);
    });
})();

// ACCESS_CUSTOM_KEEP_READONLY_VISIBLE
// Keep empty read-only form controls visible instead of hiding them (replaces core base_control.js edit)
(function () {
    if (frappe.ui && frappe.ui.form && frappe.ui.form.Control && !frappe.ui.form.Control.__access_custom_patched) {
        const origGetStatus = frappe.ui.form.Control.prototype.get_status;
        frappe.ui.form.Control.prototype.get_status = function (explain) {
            const status = origGetStatus.call(this, explain);
            if (status === "None" && this.doctype && !this.only_input) {
                let perm_status = frappe.perm.get_field_display_status(
                    this.df,
                    frappe.model.get_doc(this.doctype, this.docname),
                    this.perm || (this.frm && this.frm.perm),
                    false
                );
                if (
                    perm_status === "Write" &&
                    (this.grid || (this.layout && this.layout.grid && !cint(this.df.allow_on_submit)))
                ) {
                    const grid = this.grid || this.layout.grid;
                    if (grid && grid.display_status == "Read") {
                        perm_status = "Read";
                    }
                }
                if (perm_status === "Read") {
                    return "Read";
                }
            }
            return status;
        };
        frappe.ui.form.Control.__access_custom_patched = true;
    }
})();

// Rename sidebar 'PUBLIC' section label to 'AHI Connect'
(function () {
    function renamePublicSidebarLabel() {
        var $section = $('.standard-sidebar-section[data-title="Public"]');
        var itemFontSize = $section.find('.sidebar-item-label').first().css('font-size') || '14px';
        $section.find('.section-title').each(function () {
            var $el = $(this);
            if ($el.text().trim() !== "AHI Connect") {
                $el.text("AHI Connect");
            }
            $el.css({
                "text-transform": "none",
                "font-size": itemFontSize,
                "font-weight": "700",
                "letter-spacing": "normal"
            });
        });
    }

    if (typeof frappe !== "undefined") {
        frappe.after_ajax(renamePublicSidebarLabel);
    }

    $(document).ready(function () {
        renamePublicSidebarLabel();
        if (typeof MutationObserver !== "undefined") {
            var observer = new MutationObserver(function () {
                renamePublicSidebarLabel();
            });
            observer.observe(document.body, { childList: true, subtree: true });
        }
    });

    $(document).on("app_ready page-change route-change", function () {
        renamePublicSidebarLabel();
        setTimeout(renamePublicSidebarLabel, 100);
        setTimeout(renamePublicSidebarLabel, 400);
    });
})();

// Redirect navbar logo click & hidden Home page: HR/Admin -> Masters, others -> Policies
(function () {
    function isHrOrAdminUser() {
        if (typeof frappe === "undefined" || !frappe.session) return true;
        if (frappe.session.user === "Administrator") return true;
        if (frappe.user && frappe.user.has_role) {
            return (
                frappe.user.has_role("HR Manager") ||
                frappe.user.has_role("HR User") ||
                frappe.user.has_role("System Manager") ||
                frappe.user.has_role("Administrator")
            );
        }
        return true;
    }

    function redirectLogoAndHome() {
        var hrUser = isHrOrAdminUser();
        var targetWorkspace = hrUser ? "Masters" : "Policies";
        var targetHref = hrUser ? "/app/masters" : "/app/policies";

        var $logo = $(".navbar-brand.navbar-home");
        if ($logo.length) {
            if ($logo.attr("href") !== targetHref) {
                $logo.attr("href", targetHref);
            }
            if (!$logo.data("ahiHomeBound")) {
                $logo.data("ahiHomeBound", true);
                $logo.on("click", function (e) {
                    if (typeof frappe !== "undefined" && frappe.set_route) {
                        e.preventDefault();
                        frappe.set_route("Workspaces", targetWorkspace);
                    }
                });
            }
        }

        if (typeof frappe !== "undefined" && frappe.get_route) {
            var route = frappe.get_route() || [];
            var p = window.location.pathname;
            if (
                (route[0] === "Workspaces" && route[1] === "Home") ||
                (!hrUser && route[0] === "Workspaces" && route[1] === "Masters") ||
                p === "/app" ||
                p === "/app/" ||
                p === "/app/home" ||
                (!hrUser && p === "/app/masters")
            ) {
                frappe.set_route("Workspaces", targetWorkspace);
            }
        }
    }

    if (typeof frappe !== "undefined" && frappe.after_ajax) {
        frappe.after_ajax(redirectLogoAndHome);
    }
    $(document).ready(redirectLogoAndHome);
    $(document).on("app_ready page-change route-change", function () {
        redirectLogoAndHome();
        setTimeout(redirectLogoAndHome, 100);
    });
})();

// 10-minute idle auto-logout across all open ERP tabs
(function () {
    var IDLE_TIMEOUT_MS = 10 * 60 * 1000;
    var CHECK_INTERVAL_MS = 15 * 1000;
    var THROTTLE_MS = 2000;
    var lastWrite = 0;
    var loggingOut = false;
    var initialized = false;

    function getStorageKey() {
        var user = (typeof frappe !== "undefined" && frappe.session && frappe.session.user) || "";
        return user && user !== "Guest" ? "ahi_last_activity_" + user : null;
    }

    function recordActivity(force) {
        if (loggingOut) return;
        var key = getStorageKey();
        if (!key) return;
        var now = Date.now();
        if (!force && now - lastWrite < THROTTLE_MS) return;
        lastWrite = now;
        try {
            localStorage.setItem(key, String(now));
        } catch (e) {}
    }

    function performLogout() {
        if (loggingOut) return;
        loggingOut = true;
        var key = getStorageKey();
        try {
            if (key) localStorage.removeItem(key);
            localStorage.setItem("ahi_idle_logged_out", String(Date.now()));
        } catch (e) {}

        var redirect = function () {
            window.location.href = "/login";
        };
        setTimeout(redirect, 2000);

        if (typeof frappe !== "undefined" && frappe.call) {
            frappe.call({
                method: "logout",
                callback: redirect,
                error: redirect
            });
        } else {
            redirect();
        }
    }

    function checkIdle() {
        if (loggingOut) return;
        var key = getStorageKey();
        if (!key) return;
        var raw = null;
        try {
            raw = localStorage.getItem(key);
        } catch (e) {}
        if (!raw) {
            recordActivity(true);
            return;
        }
        var last = parseInt(raw, 10);
        if (!isNaN(last) && Date.now() - last >= IDLE_TIMEOUT_MS) {
            performLogout();
        }
    }

    function initIdleTracker() {
        if (initialized) return;
        var key = getStorageKey();
        if (!key) return;
        initialized = true;

        // Fresh login / page load starts or refreshes active timestamp
        recordActivity(true);

        var events = ["mousemove", "mousedown", "keydown", "scroll", "touchstart", "click"];
        events.forEach(function (evt) {
            document.addEventListener(evt, function () {
                recordActivity(false);
            }, { passive: true, capture: true });
        });

        document.addEventListener("visibilitychange", function () {
            if (document.visibilityState === "visible") {
                checkIdle();
            }
        });
        window.addEventListener("focus", checkIdle);
        window.addEventListener("storage", function (e) {
            if (e.key === "ahi_idle_logged_out" && e.newValue && !loggingOut) {
                loggingOut = true;
                window.location.href = "/login";
            }
        });

        setInterval(checkIdle, CHECK_INTERVAL_MS);
    }

    $(document).on("app_ready", initIdleTracker);
    $(document).ready(initIdleTracker);
})();

// Show 'My Profile' instead of 'Employees' for non-HR users and open their Employee form directly
(function () {
    var cachedEmpId = undefined;
    var fetchingEmp = false;

    function isHrOrAdmin() {
        if (typeof frappe === "undefined" || !frappe.session) return true;
        if (frappe.session.user === "Administrator") return true;
        if (frappe.user && frappe.user.has_role) {
            return (
                frappe.user.has_role("HR Manager") ||
                frappe.user.has_role("HR User") ||
                frappe.user.has_role("System Manager") ||
                frappe.user.has_role("Administrator")
            );
        }
        return true;
    }

    function getMyEmployeeId(cb) {
        if (cachedEmpId !== undefined) {
            cb(cachedEmpId);
            return;
        }
        if (fetchingEmp) {
            setTimeout(function () { getMyEmployeeId(cb); }, 100);
            return;
        }
        fetchingEmp = true;
        frappe.db.get_value("Employee", { user_id: frappe.session.user }, "name")
            .then(function (r) {
                cachedEmpId = (r && r.message && r.message.name) || null;
                fetchingEmp = false;
                cb(cachedEmpId);
            })
            .catch(function () {
                cachedEmpId = null;
                fetchingEmp = false;
                cb(null);
            });
    }

    function openMyProfile() {
        getMyEmployeeId(function (empId) {
            if (empId) {
                frappe.set_route("Form", "Employee", empId);
            } else {
                frappe.msgprint(__("No Employee profile is linked to your user account."));
            }
        });
    }

    function applyMyProfileSidebar() {
        if (typeof frappe === "undefined" || !frappe.session || frappe.session.user === "Guest") return;
        if (isHrOrAdmin()) return;

        var $links = $('a.item-anchor[href="/app/employees"], .sidebar-item-container[item-name="Employees"] a.item-anchor');
        $links.each(function () {
            var $link = $(this);
            var $label = $link.find('.sidebar-item-label');
            if ($label.length && $label.text().trim() !== "My Profile") {
                $label.text("My Profile");
            }
            if ($link.attr("title") !== "My Profile") {
                $link.attr("title", "My Profile");
            }
            if (!$link.data("ahiMyProfileBound")) {
                $link.data("ahiMyProfileBound", true);
                $link.on("click", function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    openMyProfile();
                });
            }
        });

        if (frappe.get_route) {
            var route = frappe.get_route() || [];
            if (
                (route[0] === "Workspaces" && route[1] === "Employees") ||
                window.location.pathname === "/app/employees"
            ) {
                openMyProfile();
            }
        }
    }

    if (typeof frappe !== "undefined" && frappe.after_ajax) {
        frappe.after_ajax(applyMyProfileSidebar);
    }
    $(document).ready(function () {
        applyMyProfileSidebar();
        if (typeof MutationObserver !== "undefined") {
            var obs = new MutationObserver(applyMyProfileSidebar);
            obs.observe(document.body, { childList: true, subtree: true });
        }
    });
    $(document).on("app_ready page-change route-change", function () {
        applyMyProfileSidebar();
        setTimeout(applyMyProfileSidebar, 100);
        setTimeout(applyMyProfileSidebar, 400);
    });
})();

// Clicking HR in sidebar opens Employees (for HR/Admin) or My Profile (for others), while keeping Performance & Leaves expandable
(function () {
    function isHrOrAdminFlag() {
        if (typeof frappe === "undefined" || !frappe.session) return true;
        if (frappe.session.user === "Administrator") return true;
        if (frappe.user && frappe.user.has_role) {
            return (
                frappe.user.has_role("HR Manager") ||
                frappe.user.has_role("HR User") ||
                frappe.user.has_role("System Manager") ||
                frappe.user.has_role("Administrator")
            );
        }
        return true;
    }

    function redirectFromHrWorkspace() {
        if (typeof frappe === "undefined" || !frappe.session || frappe.session.user === "Guest") return;

        // Bind direct click on HR sidebar item
        $('a.item-anchor[href="/app/hr"], .sidebar-item-container[item-name="HR"] > .desk-sidebar-item > a.item-anchor').each(function () {
            var $link = $(this);
            if (!$link.data("ahiHrRedirectBound")) {
                $link.data("ahiHrRedirectBound", true);
                $link.on("click", function (e) {
                    // Expand HR children if collapsed
                    var $container = $link.closest(".sidebar-item-container");
                    var $children = $container.children(".sidebar-child-item");
                    if ($children.length && $children.hasClass("hide")) {
                        $container.find(".drop-icon").first().trigger("click");
                    }
                    if (isHrOrAdminFlag()) {
                        e.preventDefault();
                        e.stopPropagation();
                        frappe.set_route("Workspaces", "Employees");
                    } else {
                        e.preventDefault();
                        e.stopPropagation();
                        var $myProfile = $('a.item-anchor[href="/app/employees"]').first();
                        if ($myProfile.length) {
                            $myProfile.trigger("click");
                        } else {
                            frappe.set_route("Workspaces", "Employees");
                        }
                    }
                });
            }
        });

        // Also redirect if user lands directly on /app/hr
        if (frappe.get_route) {
            var route = frappe.get_route() || [];
            if ((route[0] === "Workspaces" && route[1] === "HR") || window.location.pathname === "/app/hr") {
                frappe.set_route("Workspaces", "Employees");
            }
        }
    }

    if (typeof frappe !== "undefined" && frappe.after_ajax) {
        frappe.after_ajax(redirectFromHrWorkspace);
    }
    $(document).ready(function () {
        redirectFromHrWorkspace();
        if (typeof MutationObserver !== "undefined") {
            var obs = new MutationObserver(redirectFromHrWorkspace);
            obs.observe(document.body, { childList: true, subtree: true });
        }
    });
    $(document).on("app_ready page-change route-change", function () {
        redirectFromHrWorkspace();
        setTimeout(redirectFromHrWorkspace, 100);
    });
})();

// Hide 'Appraisal Cycle' (in Performance) and 'Leave Type' (in Leaves) for non-HR/Admin employees
(function () {
    function canSeeHrMasterShortcuts() {
        if (typeof frappe === "undefined" || !frappe.session) return true;
        if (frappe.session.user === "Administrator") return true;
        if (frappe.user && frappe.user.has_role) {
            return (
                frappe.user.has_role("HR Manager") ||
                frappe.user.has_role("HR User") ||
                frappe.user.has_role("HR Approver") ||
                frappe.user.has_role("System Manager") ||
                frappe.user.has_role("Administrator")
            );
        }
        return true;
    }

    function hideHrMastersInWorkspaces() {
        if (typeof frappe === "undefined" || !frappe.session || frappe.session.user === "Guest") return;

        var route = (frappe.get_route && frappe.get_route()) || [];
        var wsName = route[0] === "Workspaces" ? route[1] : "";
        var pathName = window.location.pathname;

        // Contract Mgmt: hide Consultant Master from everyone except Administrator / System Manager (including HR)
        var isAdminOnly = (
            frappe.session.user === "Administrator" ||
            (frappe.user && frappe.user.has_role && (frappe.user.has_role("Administrator") || frappe.user.has_role("System Manager")))
        );
        if (!isAdminOnly && (wsName === "Contract Mgmt" || pathName === "/app/contract-mgmt")) {
            $(".links-widget-box a.link-item").each(function () {
                var $a = $(this);
                var title = ($a.attr("title") || $a.find(".link-text").text() || $a.text() || "").trim();
                var href = $a.attr("href") || "";
                if (title === "Consultant Master" || href.indexOf("/app/consultant-master") !== -1) {
                    $a.hide();
                }
            });
        }

        if (canSeeHrMasterShortcuts()) return;

        // Performance: hide Appraisal Cycle shortcut
        if (wsName === "Performance" || pathName === "/app/performance") {
            $(".shortcut-widget-box").each(function () {
                var $box = $(this);
                var title = ($box.find(".widget-title").text() || $box.attr("aria-label") || "").trim();
                if (title === "Appraisal Cycle") {
                    var $col = $box.closest(".ce-block");
                    ($col.length ? $col : $box).hide();
                }
            });
        }

        // Leaves: hide Leave Type link (and its empty Leaves card if no visible links remain)
        if (wsName === "Leaves" || pathName === "/app/leaves") {
            $(".links-widget-box").each(function () {
                var $card = $(this);
                $card.find("a.link-item").each(function () {
                    var $a = $(this);
                    var title = ($a.attr("title") || $a.find(".link-text").text() || $a.text() || "").trim();
                    var href = $a.attr("href") || "";
                    if (title === "Leave Type" || href.indexOf("/app/leave-type") !== -1) {
                        $a.hide();
                    }
                });
                if ($card.find("a.link-item:visible").length === 0) {
                    var $col = $card.closest(".ce-block");
                    ($col.length ? $col : $card).hide();
                }
            });
        }
    }

    if (typeof frappe !== "undefined" && frappe.after_ajax) {
        frappe.after_ajax(hideHrMastersInWorkspaces);
    }
    $(document).ready(function () {
        hideHrMastersInWorkspaces();
        if (typeof MutationObserver !== "undefined") {
            var obs = new MutationObserver(hideHrMastersInWorkspaces);
            obs.observe(document.body, { childList: true, subtree: true });
        }
    });
    $(document).on("app_ready page-change route-change", function () {
        hideHrMastersInWorkspaces();
        setTimeout(hideHrMastersInWorkspaces, 100);
        setTimeout(hideHrMastersInWorkspaces, 400);
    });
})();

// Hide Comments and Activity sections globally for all non-Admin users
(function () {
    function applyGlobalTimelineVisibility() {
        if (typeof frappe === "undefined") return;
        var user = (frappe.session && frappe.session.user) || "";
        var roles = (frappe.user_roles && Array.isArray(frappe.user_roles))
            ? frappe.user_roles
            : ((frappe.boot && frappe.boot.user && frappe.boot.user.roles) || []);
        var isAdmin = user === "Administrator" || roles.indexOf("System Manager") !== -1;

        if (!isAdmin) {
            frappe.dom.set_style(
                ".form-footer, .timeline, .new-timeline, .timeline-message-box, .comment-box { display: none !important; }",
                "ahi-global-hide-comments-activity"
            );
        } else {
            frappe.dom.set_style("", "ahi-global-hide-comments-activity");
        }
    }

    if (typeof frappe !== "undefined" && frappe.after_ajax) {
        frappe.after_ajax(applyGlobalTimelineVisibility);
    }
    $(document).ready(applyGlobalTimelineVisibility);
    $(document).on("app_ready page-change route-change", applyGlobalTimelineVisibility);
})();
