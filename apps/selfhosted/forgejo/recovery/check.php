<?php
// Verify only the disposable repository secret, never enumerate credentials.
// See Forgejo models/secret/secret.go and modules/keying/keying.go.
declare(strict_types=1);
error_reporting(0);
umask(0077);

try {
    // SQLite must see the WAL next to the database. It rebuilds the WAL index.
    $source = '/var/lib/gitea/data/forgejo.db';
    $copy = '/tmp/forgejo.db';
    foreach (['', '-wal', '-journal'] as $suffix) {
        if ($suffix === '' || file_exists($source . $suffix)) {
            if (!copy($source . $suffix, $copy . $suffix)) {
                throw new RuntimeException();
            }
        }
    }
    $db = new SQLite3($copy, SQLITE3_OPEN_READWRITE);
    if ($db->querySingle('PRAGMA integrity_check') !== 'ok') {
        throw new RuntimeException();
    }
    echo "SQLite integrity verified\n";

    $repo = getenv('PROBE_REPO_ID');
    $expected = getenv('PROBE_SHA256');
    if ($repo === 'absent' && $expected === 'absent') {
        echo "Recovery without a drill fixture\n";
        exit(0);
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
    exit(1);
}
