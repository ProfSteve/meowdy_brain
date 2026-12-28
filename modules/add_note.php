<?php
try {
    $db_path = __DIR__ . '/../data/meowdybrain.db';
    $db = new PDO('sqlite:' . $db_path);
    $db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

    $content = trim((string)($_POST['note_content'] ?? ''));
    if ($content !== '') {
        $stmt = $db->prepare('INSERT INTO notes (content) VALUES (?)');
        $stmt->execute([$content]);
    }
    header('Location: ../index.php');
    exit();
} catch (Exception $e) {
    error_log('Add note error: ' . $e->getMessage());
    http_response_code(500);
    echo 'Failed to save note.';
}