<?php
// dashboard.php
// Main dashboard page for the Inventory Demand Forecasting system.

require_once 'functions.php';
require_once 'config.php';

start_secure_session();

if (!is_logged_in()) {
    redirect('login.php');
}

$logged_in_user_id = $_SESSION['user_id'];
$logged_in_user_name = $_SESSION['user_name'] ?? 'User';
?>

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard - Inventory Demand Forecasting</title>
    <link rel="stylesheet" href="styles.css">
</head>
<body>

    <?php require_once 'navbar.php'; ?>

    <div class="main-content">
        <div class="welcome-section">
            <h1>Welcome, <?php echo htmlspecialchars($logged_in_user_name); ?>!</h1>
            <p><b>The Inventory Demand Forecasting system is a web-based application designed 
                to assist business owners in predicting future inventory requirements using 
                historical sales data. Inventory items or products are non-seasonal from categories like Fitness Equipment, Electronics, Home Appliances etc.
                 By leveraging machine learning algorithms, the system ensures accurate demand predictions,
                 helping businesses optimize stock levels, reduce overstocking or understocking, 
                 and enhance operational efficiency. It utilizes a local CSV dataset for training machine learning models.</b></p>
        </div>

        <div class="image-section" style="text-align: center; margin: 19px 0;">
            <img src="business.jpeg" alt="Business Illustration" width="510" height="480" style="max-width: 100%; height: auto; border-radius: 9px;">
        </div>

        <div class="card-grid">
            <div class="card feature-card">
                <div class="card-body">
                    <h3 class="card-title">Upload Sales Data</h3>
                    <p class="card-text">Upload your most recent monthly sales data (CSV format) to generate forecasts.</p>
                    <a href="upload_data.php" class="btn btn-primary">Upload CSV</a>
                </div>
            </div>

            <div class="card feature-card">
                <div class="card-body">
                    <h3 class="card-title">View Forecasts</h3>
                    <p class="card-text">See the predicted demand for your products for the upcoming month.</p>
                    <a href="results.php" class="btn btn-primary">View Results</a>
                </div>
            </div>

            <div class="card feature-card">
                <div class="card-body">
                    <h3 class="card-title">Compare Models</h3>
                    <p class="card-text">Analyze the performance of Linear Regression and Random Forest models using MAE, RMSE, and R².</p>
                    <a href="results.php" class="btn btn-primary">See Metrics</a>
                </div>
            </div>

            <div class="card feature-card">
                <div class="card-body">
                    <h3 class="card-title">Manage Account</h3>
                    <p class="card-text">View your upload history and account details (future feature).</p>
                    <a href="#" class="btn btn-secondary" onclick="alert('Account management features coming soon!'); return false;">Manage</a>
                </div>
            </div>
        </div>

        <div class="footer-note">
            <p>This system uses machine learning to predict inventory needs. Ensure your uploaded data is accurate for best results.</p>
        </div>
    </div>

</body>
</html>
