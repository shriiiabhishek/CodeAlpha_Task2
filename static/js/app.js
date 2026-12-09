(function () {
  'use strict';

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) {
      return meta.content;
    }
    var input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
  }

  function escapeHtml(value) {
    var div = document.createElement('div');
    div.textContent = value == null ? '' : String(value);
    return div.innerHTML;
  }

  function showToast(message) {
    var container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    var toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(function () {
      toast.remove();
    }, 2800);
  }

  if (typeof Intl !== 'undefined' && Intl.DateTimeFormat) {
    var localTimeFormatter = new Intl.DateTimeFormat(undefined, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit'
    });
    document.querySelectorAll('[data-local-time]').forEach(function (element) {
      var date = new Date(element.getAttribute('datetime'));
      if (!isNaN(date.getTime())) {
        element.textContent = localTimeFormatter.format(date);
      }
    });
  }

  var presenceUrl = document.body.getAttribute('data-presence-url');
  if (presenceUrl && window.fetch) {
    var sendPresenceHeartbeat = function () {
      fetch(presenceUrl, {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'X-CSRFToken': getCsrfToken(),
          'X-Requested-With': 'XMLHttpRequest',
          'Accept': 'application/json'
        }
      }).then(function (response) {
        if (!response.ok) {
          console.error('Presence heartbeat failed with status ' + response.status + '.');
        }
      }).catch(function (error) {
        console.error('Presence heartbeat failed.', error);
      });
    };
    window.setInterval(sendPresenceHeartbeat, 60000);
    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) {
        sendPresenceHeartbeat();
      }
    });
  }

  // Mobile Menu Toggle
  var mobileToggle = document.getElementById('mobile-menu-toggle');
  var mobileDrawer = document.getElementById('mobile-nav-drawer');
  if (mobileToggle && mobileDrawer) {
    mobileToggle.addEventListener('click', function () {
      var expanded = mobileDrawer.classList.toggle('is-open');
      mobileToggle.setAttribute('aria-expanded', expanded ? 'true' : 'false');
    });
  }

  // Demo Credential Auto-Fill on Login Page
  document.querySelectorAll('[data-demo-fill]').forEach(function (button) {
    button.addEventListener('click', function () {
      var username = button.getAttribute('data-username');
      var password = button.getAttribute('data-password');
      var identifierInput = document.getElementById('id_identifier');
      var passwordInput = document.getElementById('id_password');
      if (identifierInput && passwordInput) {
        identifierInput.value = username;
        passwordInput.value = password;
        identifierInput.focus();
      }
    });
  });

  // Image Preview for Post Composer & Profile Avatar
  var postImageInput = document.getElementById('id_post_image');
  var postPreviewBox = document.getElementById('post-image-preview-box');
  var postPreviewImg = document.getElementById('post-image-preview');
  var clearPostImageBtn = document.getElementById('clear-post-image');

  if (postImageInput && postPreviewBox && postPreviewImg) {
    postImageInput.addEventListener('change', function () {
      var file = postImageInput.files && postImageInput.files[0];
      if (!file) {
        postPreviewBox.hidden = true;
        return;
      }
      var reader = new FileReader();
      reader.onload = function (event) {
        postPreviewImg.src = event.target.result;
        postPreviewBox.hidden = false;
      };
      reader.readAsDataURL(file);
    });

    if (clearPostImageBtn) {
      clearPostImageBtn.addEventListener('click', function () {
        postImageInput.value = '';
        postPreviewImg.removeAttribute('src');
        postPreviewBox.hidden = true;
      });
    }
  }

  var avatarInput = document.getElementById('id_avatar');
  var avatarPreviewImg = document.getElementById('avatar-preview-img');
  if (avatarInput && avatarPreviewImg) {
    avatarInput.addEventListener('change', function () {
      var file = avatarInput.files && avatarInput.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function (event) {
        avatarPreviewImg.src = event.target.result;
        avatarPreviewImg.hidden = false;
      };
      reader.readAsDataURL(file);
    });
  }

  // AJAX Like / Unlike
  document.addEventListener('click', function (event) {
    var likeBtn = event.target.closest('[data-like-btn]');
    if (!likeBtn) return;
    event.preventDefault();

    var url = likeBtn.getAttribute('data-url');
    var postId = likeBtn.getAttribute('data-post-id');

    fetch(url, {
      method: 'POST',
      headers: {
        'X-CSRFToken': getCsrfToken(),
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json',
      },
      credentials: 'same-origin',
    })
      .then(function (res) {
        if (!res.ok) throw new Error('Request failed');
        return res.json();
      })
      .then(function (data) {
        if (data.status !== 'ok') return;
        likeBtn.classList.toggle('is-liked', data.liked);
        likeBtn.setAttribute('aria-pressed', data.liked ? 'true' : 'false');
        var labelSpan = likeBtn.querySelector('[data-like-label]');
        if (labelSpan) {
          labelSpan.textContent = data.liked ? 'Liked' : 'Like';
        }
        var countEl = document.querySelector('[data-like-count="' + postId + '"]');
        if (countEl) {
          countEl.textContent = data.likes_count + (data.likes_count === 1 ? ' like' : ' likes');
        }
      })
      .catch(function () {
        showToast('Could not update like. Please try again.');
      });
  });

  // Toggle Comments Drawer
  document.addEventListener('click', function (event) {
    var toggleBtn = event.target.closest('[data-toggle-comments]');
    if (!toggleBtn) return;
    var postId = toggleBtn.getAttribute('data-post-id');
    var section = document.getElementById('comments-section-' + postId);
    if (section) {
      section.classList.toggle('is-collapsed');
      var input = section.querySelector('.comment-input');
      if (input && !section.classList.contains('is-collapsed')) {
        input.focus();
      }
    }
  });

  // AJAX Add Comment
  document.addEventListener('submit', function (event) {
    var form = event.target.closest('[data-comment-form]');
    if (!form) return;
    event.preventDefault();

    var postId = form.getAttribute('data-post-id');
    var input = form.querySelector('input[name="content"]');
    var content = input ? input.value.trim() : '';
    if (!content) return;

    var formData = new FormData(form);
    fetch(form.action, {
      method: 'POST',
      body: formData,
      headers: {
        'X-CSRFToken': getCsrfToken(),
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json',
      },
      credentials: 'same-origin',
    })
      .then(function (res) {
        if (!res.ok) throw new Error('Failed to post comment');
        return res.json();
      })
      .then(function (data) {
        if (data.status !== 'ok') return;
        var list = document.getElementById('comments-list-' + postId);
        if (list) {
          var c = data.comment;
          var avatarHtml = c.author_avatar_url
            ? '<img src="' + escapeHtml(c.author_avatar_url) + '" alt="' + escapeHtml(c.author_name) + '" class="avatar avatar-sm">'
            : '<span class="avatar-fallback avatar-sm">' + escapeHtml(c.author_initials) + '</span>';

          var item = document.createElement('div');
          item.className = 'comment-item';
          item.id = 'comment-item-' + c.id;
          item.innerHTML =
            avatarHtml +
            '<div class="comment-body-wrap">' +
            '<div class="comment-header">' +
            '<div><a href="' + escapeHtml(c.profile_url) + '" class="comment-author">' + escapeHtml(c.author_name) + '</a>' +
            ' <span class="comment-meta">· just now</span></div>' +
            '<button type="button" class="btn btn-danger-ghost btn-sm" data-delete-comment data-comment-id="' + c.id + '" data-post-id="' + postId + '" data-url="' + escapeHtml(c.delete_url) + '">Delete</button>' +
            '</div>' +
            '<p class="comment-text">' + escapeHtml(c.content) + '</p>' +
            '</div>';
          list.appendChild(item);
        }
        var countEl = document.querySelector('[data-comment-count="' + postId + '"]');
        if (countEl) {
          countEl.textContent = data.comments_count + (data.comments_count === 1 ? ' comment' : ' comments');
        }
        if (input) input.value = '';
      })
      .catch(function () {
        showToast('Could not add comment.');
      });
  });

  // AJAX Delete Comment
  document.addEventListener('click', function (event) {
    var delBtn = event.target.closest('[data-delete-comment]');
    if (!delBtn) return;
    event.preventDefault();

    var url = delBtn.getAttribute('data-url');
    var commentId = delBtn.getAttribute('data-comment-id');
    var postId = delBtn.getAttribute('data-post-id');

    fetch(url, {
      method: 'POST',
      headers: {
        'X-CSRFToken': getCsrfToken(),
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json',
      },
      credentials: 'same-origin',
    })
      .then(function (res) {
        if (!res.ok) throw new Error('Delete failed');
        return res.json();
      })
      .then(function (data) {
        if (data.status !== 'ok') return;
        var item = document.getElementById('comment-item-' + commentId);
        if (item) item.remove();
        var countEl = document.querySelector('[data-comment-count="' + postId + '"]');
        if (countEl) {
          countEl.textContent = data.comments_count + (data.comments_count === 1 ? ' comment' : ' comments');
        }
      })
      .catch(function () {
        showToast('Could not delete comment.');
      });
  });

  // AJAX Follow / Unfollow
  document.addEventListener('click', function (event) {
    var followBtn = event.target.closest('[data-follow-btn]');
    if (!followBtn) return;
    event.preventDefault();

    var url = followBtn.getAttribute('data-url');
    var targetUsername = followBtn.getAttribute('data-username');

    fetch(url, {
      method: 'POST',
      headers: {
        'X-CSRFToken': getCsrfToken(),
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json',
      },
      credentials: 'same-origin',
    })
      .then(function (res) {
        if (!res.ok) throw new Error('Follow request failed');
        return res.json();
      })
      .then(function (data) {
        if (data.status !== 'ok') return;
        document.querySelectorAll('[data-follow-btn][data-username="' + targetUsername + '"]').forEach(function (btn) {
          btn.textContent = data.following ? 'Following' : 'Follow';
          btn.classList.toggle('btn-primary', !data.following);
          btn.classList.toggle('btn-outline', data.following);
          btn.setAttribute('aria-pressed', data.following ? 'true' : 'false');
        });
        document.querySelectorAll('[data-user-followers-count="' + targetUsername + '"]').forEach(function (el) {
          el.textContent = data.followers_count;
        });
        document.querySelectorAll('[data-my-following-count]').forEach(function (el) {
          el.textContent = data.my_following_count;
        });
        showToast(data.following ? 'Followed @' + targetUsername : 'Unfollowed @' + targetUsername);
      })
      .catch(function () {
        showToast('Could not update connection.');
      });
  });

  // Edit & Delete Post Modals (zero window.alert / window.confirm)
  var editModal = document.getElementById('edit-post-modal');
  var editForm = document.getElementById('edit-post-modal-form');
  var editTextarea = document.getElementById('edit-post-textarea');
  var deleteModal = document.getElementById('delete-post-modal');
  var deleteForm = document.getElementById('delete-post-modal-form');
  var activeDeletePostId = null;

  document.addEventListener('click', function (event) {
    var editBtn = event.target.closest('[data-open-edit-modal]');
    if (editBtn && editModal && editForm && editTextarea) {
      event.preventDefault();
      var postId = editBtn.getAttribute('data-post-id');
      var editUrl = editBtn.getAttribute('data-url');
      var contentEl = document.getElementById('post-content-' + postId);
      editForm.action = editUrl;
      editForm.setAttribute('data-post-id', postId);
      editTextarea.value = contentEl ? contentEl.textContent.trim() : '';
      editModal.classList.add('is-open');
      editTextarea.focus();
      return;
    }

    var deleteBtn = event.target.closest('[data-open-delete-modal]');
    if (deleteBtn && deleteModal && deleteForm) {
      event.preventDefault();
      activeDeletePostId = deleteBtn.getAttribute('data-post-id');
      deleteForm.action = deleteBtn.getAttribute('data-url');
      deleteModal.classList.add('is-open');
      return;
    }

    if (event.target.closest('[data-close-modal]') || event.target === editModal || event.target === deleteModal) {
      if (editModal) editModal.classList.remove('is-open');
      if (deleteModal) deleteModal.classList.remove('is-open');
    }
  });

  if (editForm) {
    editForm.addEventListener('submit', function (event) {
      event.preventDefault();
      var postId = editForm.getAttribute('data-post-id');
      var formData = new FormData(editForm);

      fetch(editForm.action, {
        method: 'POST',
        body: formData,
        headers: {
          'X-CSRFToken': getCsrfToken(),
          'X-Requested-With': 'XMLHttpRequest',
          'Accept': 'application/json',
        },
        credentials: 'same-origin',
      })
        .then(function (res) {
          if (!res.ok) throw new Error('Update failed');
          return res.json();
        })
        .then(function (data) {
          if (data.status !== 'ok') return;
          var contentEl = document.getElementById('post-content-' + postId);
          if (contentEl) {
            contentEl.textContent = data.content;
          }
          if (editModal) editModal.classList.remove('is-open');
          showToast('Post updated.');
        })
        .catch(function () {
          showToast('Could not save post changes.');
        });
    });
  }

  if (deleteForm) {
    deleteForm.addEventListener('submit', function (event) {
      event.preventDefault();
      fetch(deleteForm.action, {
        method: 'POST',
        headers: {
          'X-CSRFToken': getCsrfToken(),
          'X-Requested-With': 'XMLHttpRequest',
          'Accept': 'application/json',
        },
        credentials: 'same-origin',
      })
        .then(function (res) {
          if (!res.ok) throw new Error('Delete failed');
          return res.json();
        })
        .then(function (data) {
          if (data.status !== 'ok') return;
          var card = document.getElementById('post-card-' + activeDeletePostId);
          if (card) card.remove();
          if (deleteModal) deleteModal.classList.remove('is-open');
          showToast('Post deleted.');
        })
        .catch(function () {
          showToast('Could not delete post.');
        });
    });
  }
})();
