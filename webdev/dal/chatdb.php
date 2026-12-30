<?php
    // Default settings retain compatibility with a standard local XAMPP install.
    // Docker supplies connection parameters through environment variables.
    function chatConnection() {
        $conn = new mysqli(
            getenv("DB_HOST") ?: "localhost",
            getenv("DB_USER") ?: "root",
            getenv("DB_PASSWORD") !== false ? getenv("DB_PASSWORD") : "",
            getenv("DB_NAME") ?: "chat",
            (int)(getenv("DB_PORT") ?: 3306)
        );
        $conn->set_charset("utf8mb4");
        return $conn;
    }

    function getHistory() {
        $conn = chatConnection();
        $cursor = $conn->query("SELECT * FROM messages ORDER BY Timestamp DESC, MessageID DESC");
        $messages = $cursor->fetch_all();
        $conn->close();
        return $messages;
    }

    function addMessage($user, $message) {
        $conn = chatConnection();
        $stmt = $conn->prepare("INSERT INTO messages(UserName, Message) VALUES (?, ?)");
        $stmt->bind_param("ss", $user, $message);
        $stmt->execute();
        $stmt->close();
        $conn->close();
    }
