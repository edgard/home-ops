<?php
// Check the stopped database. Only the drill may read a disposable secret.
// See Forgejo models/secret/secret.go and modules/keying/keying.go.
declare(strict_types=1);
error_reporting(0);
umask(0077);

// Only this serial init container mounts the scratch emptyDir. Never follow
// links, recurse, or reuse a partial copy after an interrupted attempt.
function clearScratch(): bool
{
    if (is_link('/scratch') || ($files = scandir('/scratch')) === false) {
        return false;
    }
    foreach (array_diff($files, ['.', '..']) as $file) {
        $path = '/scratch/' . $file;
        if (!preg_match('/^forgejo\.db(-wal|-shm|-journal)?$/D', $file)
            || is_link($path) || !is_file($path) || !unlink($path)) {
            return false;
        }
    }
    return true;
}

try {
    // SQLite must see the WAL next to the database. It rebuilds the WAL index.
    $source = '/var/lib/gitea/data/forgejo.db';
    if (!clearScratch() || is_link(dirname($source))) {
        throw new RuntimeException();
    }
    $copy = '/scratch/forgejo.db';
    $files = scandir(dirname($source));
    $sizes = [];
    // Reserve room for journal replay plus 256 MiB for SHM and filesystem overhead.
    $needed = 256 << 20;
    foreach (['', '-wal', '-journal'] as $suffix) {
        if ($suffix === '' || in_array(basename($source) . $suffix, $files, true)) {
            $path = $source . $suffix;
            if (is_link($path) || !is_file($path) || ($size = filesize($path)) === false
                || ($suffix === '' && $size === 0)) {
                throw new RuntimeException();
            }
            $sizes[$suffix] = $size;
            $needed += $size * ($suffix === '' ? 1 : 2);
        }
    }
    if ($needed > (4 << 30) || $needed > disk_free_space('/scratch')) {
        fwrite(STDERR, "Insufficient SQLite scratch space\n");
        throw new RuntimeException();
    }
    foreach ($sizes as $suffix => $size) {
        $input = fopen($source . $suffix, 'rb');
        $output = fopen($copy . $suffix, 'xb');
        if (stream_copy_to_stream($input, $output, $size) !== $size
            || fstat($input)['size'] !== $size || !fclose($output)
            || filesize($copy . $suffix) !== $size) {
            throw new RuntimeException();
        }
        fclose($input);
    }
    $db = new SQLite3($copy, SQLITE3_OPEN_READWRITE);
    $db->enableExceptions(true);
    $db->exec('PRAGMA trusted_schema = OFF');
    if ($db->querySingle('PRAGMA integrity_check') !== 'ok') {
        throw new RuntimeException();
    }

    // Rootless 17.0.5 migrate creates these tables even before first login.
    // Rehearse schema changes with both the incoming and migrated database.
    $versions = ['version' => 305, 'forgejo_version' => 44];
    $required = [
        'forgejo_migration' => 'id, created_unix',
        'forgejo_sem_ver' => 'version',
        'repository' => 'id, owner_id, lower_name, default_branch, is_private',
        'repo_unit' => 'id, repo_id, type, config, default_permissions',
        'issue' => 'id, repo_id, poster_id, name, content, is_pull',
        'comment' => 'id, issue_id, poster_id, content',
        'pull_request' => 'id, issue_id, head_repo_id, base_repo_id',
        'attachment' => 'id, uuid, repo_id, issue_id, comment_id, release_id, size',
        'release' => 'id, repo_id, tag_name',
        'lfs_meta_object' => 'id, oid, size, repository_id',
        'lfs_lock' => 'id, repo_id, owner_id, path',
        'package' => 'id, owner_id, repo_id, name',
        'package_version' => 'id, package_id, version',
        'package_file' => 'id, version_id, blob_id, name',
        'package_blob' => 'id, size, hash_sha256',

        'user' => 'id, lower_name, email, passwd, salt, is_admin, is_active, prohibit_login',
        'email_address' => 'id, uid, email, is_activated',
        'user_open_id' => 'id, uid, uri',
        'login_source' => 'id, type, cfg, is_active',
        'external_login_user' => 'external_id, user_id, login_source_id',
        'session' => 'key, data, expiry',
        'two_factor' => 'id, uid, secret, scratch_hash',
        'webauthn_credential' => 'id, user_id, credential_id, public_key',
        'forgejo_auth_token' => 'id, uid, hashed_validator, expiry',
        'access_token' => 'id, uid, token_hash, token_salt, scope, resource_all_repos',
        'access_token_resource_repo' => 'id, token_id, repo_id',
        'oauth2_application' => 'id, uid, client_id, client_secret',
        'oauth2_authorization_code' => 'id, grant_id, code, valid_until',
        'oauth2_grant' => 'id, user_id, application_id, scope',
        'authorized_integration' => 'id, user_id, scope, resource_all_repos',
        'authorized_integ_resource_repo' => 'id, integ_id, repo_id',
        'public_key' => 'id, owner_id, fingerprint, content, mode',
        'deploy_key' => 'id, key_id, repo_id, mode',
        'gpg_key' => 'id, owner_id, key_id, content',
        'access' => 'id, user_id, repo_id, mode',
        'collaboration' => 'id, repo_id, user_id, mode',
        'org_user' => 'id, uid, org_id',
        'team' => 'id, org_id, authorize',
        'team_user' => 'id, team_id, uid',
        'team_repo' => 'id, team_id, repo_id',
        'team_unit' => 'id, team_id, type, access_mode',
        'protected_branch' => 'id, repo_id, branch_name, can_push',
        'protected_tag' => 'id, repo_id, name_pattern',

        'secret' => 'id, owner_id, repo_id, name, data',
        'action_runner' => 'id, uuid, owner_id, repo_id, token_hash, token_salt, deleted',
        'action_runner_token' => 'id, owner_id, repo_id, token, is_active',
        'action_user' => 'id, user_id, repo_id, trusted_with_pull_requests',
        'action_run' => 'id, repo_id, workflow_id, status',
        'action_run_job' => 'id, run_id, task_id, status',
        'action_task' => 'id, job_id, runner_id, status',
        'action_artifact' => 'id, run_id, storage_path',
        'action_schedule' => 'id, repo_id, workflow_id',
        'webhook' => 'id, repo_id, owner_id, url, is_active',
        'hook_task' => 'id, hook_id, is_delivered',
        'mirror' => 'id, repo_id, encrypted_remote_address',
        'push_mirror' => 'id, repo_id, remote_address',
    ];
    foreach (array_keys($versions + $required) as $table) {
        if ($db->querySingle("SELECT type FROM sqlite_schema WHERE name = '$table'") !== 'table') {
            throw new RuntimeException();
        }
    }
    foreach ($versions as $table => $version) {
        $rows = $db->query("SELECT id, version FROM $table");
        if ($rows->fetchArray(SQLITE3_NUM) !== [1, $version] || $rows->fetchArray()) {
            throw new RuntimeException();
        }
    }
    foreach ($required as $table => $columns) {
        $db->query("SELECT $columns FROM $table LIMIT 0");
    }
    echo "SQLite integrity and Forgejo schema verified\n";

    $repo = getenv('PROBE_REPO_ID');
    $expected = getenv('PROBE_SHA256');
    if ($repo === 'absent' && $expected === 'absent') {
        echo "Recovery without a drill fixture\n";
        return;
    }
    if (!filter_var($repo, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]])
        || !preg_match('/^[0-9a-f]{64}$/D', $expected)) {
        throw new RuntimeException();
    }
    $statement = $db->prepare(
        "SELECT id, data FROM secret WHERE owner_id = 0 AND repo_id = :repo AND name = 'RECOVERY_PROBE'"
    );
    $statement->bindValue(':repo', (int) $repo, SQLITE3_INTEGER);
    $rows = $statement->execute();
    $row = $rows->fetchArray(SQLITE3_ASSOC);
    if (!$row || $rows->fetchArray()) {
        throw new RuntimeException();
    }

    $key = hash_hkdf('sha256', file_get_contents('/keys/SECRET_KEY'), 32, 'action_secret');
    $size = SODIUM_CRYPTO_AEAD_XCHACHA20POLY1305_IETF_NPUBBYTES;
    $probe = sodium_crypto_aead_xchacha20poly1305_ietf_decrypt(
        substr($row['data'], $size),
        'data:' . pack('J', $row['id']),
        substr($row['data'], 0, $size),
        $key
    );
    if ($probe === false || !hash_equals($expected, hash('sha256', $probe))) {
        throw new RuntimeException();
    }
    echo "Repository secret verified\n";
} catch (Throwable) {
    fwrite(STDERR, "SQLite or recovery probe verification failed\n");
    $failed = true;
} finally {
    unset($input, $output, $rows, $statement, $db);
    if (isset($copy) && !clearScratch()) {
        fwrite(STDERR, "SQLite scratch cleanup failed\n");
        exit(1);
    }
}
exit(isset($failed) ? 1 : 0);
