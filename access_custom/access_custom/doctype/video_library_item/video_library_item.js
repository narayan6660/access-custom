// Copyright (c) 2026, ACCESS Health and contributors
// For license information, please see license.txt

frappe.ui.form.on('Video Library Item', {
    refresh: function(frm) {
        apply_video_library_field_visibility(frm);
        render_smart_video_player(frm);
    },
    video_url: function(frm) {
        render_smart_video_player(frm);
    }
});

function is_video_library_manager() {
    return (
        frappe.session.user === "Administrator" ||
        frappe.user.has_role("CRM Manager")
    );
}

function has_meaningful_html_content(html) {
    if (!html) return false;
    let $tmp = $("<div>").html(html);
    let text = ($tmp.text() || "").replace(/\u00a0/g, " ").trim();
    return text.length > 0 || $tmp.find("img, video, iframe, a, ul, ol, table").length > 0;
}

function apply_video_library_field_visibility(frm) {
    const is_manager = is_video_library_manager();
    const restricted_fields = [
        "duration",
        "video_url",
        "thumbnail"
    ];

    restricted_fields.forEach(fn => {
        if (frm.fields_dict[fn]) {
            frm.set_df_property(fn, "hidden", is_manager ? 0 : 1);
        }
    });

    if (!is_manager) {
        let show_desc = has_meaningful_html_content(frm.doc.description);
        if (frm.fields_dict.section_break_details) {
            frm.set_df_property("section_break_details", "hidden", show_desc ? 0 : 1);
        }
        if (frm.fields_dict.description) {
            frm.set_df_property("description", "hidden", show_desc ? 0 : 1);
            frm.set_df_property("description", "read_only", 1);
        }

        ["title", "category", "published_date"].forEach(fn => {
            if (frm.fields_dict[fn]) {
                frm.set_df_property(fn, "read_only", 1);
            }
        });
        frm.disable_save();
    } else {
        if (frm.fields_dict.section_break_details) {
            frm.set_df_property("section_break_details", "hidden", 0);
        }
        if (frm.fields_dict.description) {
            frm.set_df_property("description", "hidden", 0);
        }
    }
}

var yt_player = null;
var yt_progress_interval = null;

function render_smart_video_player(frm) {
    let url = (frm.doc.video_url || "").trim();
    let $wrapper = frm.fields_dict.player_html ? frm.fields_dict.player_html.$wrapper : null;
    if (!$wrapper) return;

    if (!url && !frm.is_new() && frm.doc.name && !is_video_library_manager()) {
        $wrapper.html(`
            <div style="padding: 24px; text-align: center; color: #64748b; font-size: 13px; margin: 10px 0;">
                Loading video player...
            </div>
        `);
        frappe.call({
            method: "access_custom.access_custom.doctype.video_library_item.video_library_item.get_video_player_url",
            args: { video_name: frm.doc.name },
            callback: function(r) {
                let fetched_url = ((r && r.message && r.message.video_url) || "").trim();
                render_player_from_url(frm, fetched_url, $wrapper);
            }
        });
        return;
    }

    render_player_from_url(frm, url, $wrapper);
}

function render_player_from_url(frm, url, $wrapper) {
    if (!url) {
        $wrapper.html(`
            <div style="padding: 30px; text-align: center; background: #f8fafc; border: 2px dashed #cbd5e1; border-radius: 10px; color: #64748b; font-size: 13px; margin: 10px 0;">
                <span style="font-size: 28px; display: block; margin-bottom: 8px;">🎬</span>
                <b>No Video Link Provided</b><br>
                Paste a Google Drive or YouTube video link above to stream and track playback.
            </div>
        `);
        return;
    }

    // Check if YouTube
    let yt_id = extract_youtube_id(url);
    if (yt_id) {
        render_youtube_api_player(frm, yt_id, $wrapper);
        return;
    }

    // Google Drive
    let drive_embed = extract_drive_embed(url);
    if (drive_embed) {
        $wrapper.html(`
            <div id="video-container" style="max-width: 860px; margin: 10px 0;">
                <div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; border-radius: 10px; background: #0f172a; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
                    <iframe src="${drive_embed}" 
                        style="position: absolute; top:0; left: 0; width: 100%; height: 100%; border: 0;" 
                        allow="autoplay; encrypted-media; picture-in-picture" 
                        allowfullscreen>
                    </iframe>
                </div>
            </div>
        `);
        return;
    }

    // Direct / Other
    $wrapper.html(`
        <div id="video-container" style="max-width: 860px; margin: 10px 0;">
            <div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; border-radius: 10px; background: #0f172a;">
                <iframe src="${url}" style="position: absolute; top:0; left: 0; width: 100%; height: 100%; border: 0;" allowfullscreen></iframe>
            </div>
        </div>
    `);
}

function extract_youtube_id(url) {
    if (url.includes("youtu.be/")) return url.split("youtu.be/")[1].split("?")[0].split("&")[0];
    if (url.includes("watch?v=")) return url.split("watch?v=")[1].split("&")[0];
    if (url.includes("embed/")) return url.split("embed/")[1].split("?")[0].split("&")[0];
    return null;
}

function extract_drive_embed(url) {
    let match = url.match(/\/d\/([a-zA-Z0-9_-]+)/);
    if (match && match[1]) return `https://drive.google.com/file/d/${match[1]}/preview`;
    let id_match = url.match(/[?&]id=([a-zA-Z0-9_-]+)/);
    if (id_match && id_match[1]) return `https://drive.google.com/file/d/${id_match[1]}/preview`;
    if (url.includes("/preview")) return url;
    return null;
}

function render_youtube_api_player(frm, video_id, $wrapper) {
    // Clear old interval
    if (yt_progress_interval) {
        clearInterval(yt_progress_interval);
        yt_progress_interval = null;
    }

    $wrapper.html(`
        <div id="video-container" style="max-width: 860px; margin: 10px 0;">
            <div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; border-radius: 10px; background: #0f172a; box-shadow: 0 4px 12px rgba(0,0,0,0.15);">
                <div id="yt-player-target" style="position: absolute; top:0; left: 0; width: 100%; height: 100%;"></div>
            </div>
            <div id="playback-progress-bar" style="margin-top: 10px; display: none;">
                <div style="display: flex; justify-content: space-between; font-size: 12px; color: #475569; margin-bottom: 4px;">
                    <span id="pb-status-text">Watching...</span>
                    <span id="pb-pct-text">0%</span>
                </div>
                <div style="background: #e2e8f0; border-radius: 4px; height: 6px; overflow: hidden;">
                    <div id="pb-bar-fill" style="background: #16a34a; width: 0%; height: 100%; transition: width 0.5s;"></div>
                </div>
            </div>
        </div>
    `);

    function initYT() {
        if (typeof YT === "undefined" || !YT.Player) {
            setTimeout(initYT, 200);
            return;
        }

        try {
            yt_player = new YT.Player("yt-player-target", {
                videoId: video_id,
                playerVars: {
                    rel: 0,
                    enablejsapi: 1,
                    modestbranding: 1
                },
                events: {
                    onStateChange: function(event) {
                        handle_yt_state_change(frm, event);
                    }
                }
            });
        } catch (e) {
            console.error("YT Player init error:", e);
        }
    }

    // Load YouTube API script if not loaded
    if (!window.YT) {
        let tag = document.createElement("script");
        tag.src = "https://www.youtube.com/iframe_api";
        let firstScriptTag = document.getElementsByTagName("script")[0];
        firstScriptTag.parentNode.insertBefore(tag, firstScriptTag);
    }

    initYT();
}

function handle_yt_state_change(frm, event) {
    // YT.PlayerState.PLAYING = 1, PAUSED = 2, ENDED = 0
    if (event.data === 1) { // Playing
        $("#playback-progress-bar").show();
        if (!yt_progress_interval) {
            yt_progress_interval = setInterval(function() {
                save_playback_progress(frm);
            }, 5000); // Record progress every 5 seconds while playing
        }
    } else if (event.data === 2 || event.data === 0) { // Paused or Ended
        save_playback_progress(frm);
        if (yt_progress_interval) {
            clearInterval(yt_progress_interval);
            yt_progress_interval = null;
        }
    }
}

function save_playback_progress(frm) {
    if (!yt_player || typeof yt_player.getCurrentTime !== "function") return;

    let current = yt_player.getCurrentTime();
    let total = yt_player.getDuration();
    if (!total || total <= 0) return;

    let pct = Math.round((current / total) * 100);
    if (pct > 100) pct = 100;

    // Update UI progress bar
    $("#pb-pct-text").text(pct + "% (" + Math.floor(current / 60) + "m / " + Math.floor(total / 60) + "m)");
    $("#pb-bar-fill").css("width", pct + "%");
    if (pct >= 90) {
        $("#pb-status-text").text("✅ Completed (90%+ watched)");
    } else {
        $("#pb-status-text").text("⏳ In Progress (" + pct + "% watched)");
    }

    // Send progress to ERPNext backend
    frappe.call({
        method: "access_custom.access_custom.doctype.video_library_item.video_library_item.update_watch_playback_progress",
        args: {
            video_name: frm.doc.name,
            current_time_sec: current,
            duration_sec: total
        }
    });
}
