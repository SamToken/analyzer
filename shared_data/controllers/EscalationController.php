<?php
// FILE: application/controllers/EscalationController.php
// LEGACY CODE - DO NOT MODIFY WITHOUT TESTING
// Last modified: 2017-03-15 by legacy_dev

class EscalationController extends Zend_Controller_Action
{
    protected $app; // ANTI-PATTERN: God object with all services

    public function init()
    {
        parent::init();

        // Initialize god object
        $this->app = Zend_Registry::get('app');

        // Services loaded: tokenManager, cache, logger, config, pdfGenerator, session, mailer, xmlParser, apiClient, db
        // External APIs: GeoLocationAPI, BackupAPI, HuaweiConfigAPI...
    }

    private function validateToken()
    {
        $token = $this->getRequest()->getHeader('X-Auth-Token');
        if (!$token) {
            throw new Exception('Token missing');
        }
        
        // Call ticketing API to validate
        $response = $this->app->ticketingApi->validate($token);
        
        if (!$response->valid) {
            $this->app->logger->error('Invalid token: ' . $token);
            throw new Exception('Invalid token');
        }
        
        return $response->user_id;
    }

    private function checkPermission($permission)
    {
        $userId = $this->validateToken();
        
        $sql = "SELECT role FROM users WHERE id = " . $userId;
        $role = $this->app->db->fetchOne($sql);
        
        if ($role !== 'admin' && $role !== 'operator') {
            $this->app->logger->warn("Permission denied for user $userId");
            throw new Exception('Permission denied');
        }
    }

    private function logAction($action, $data)
    {
        $userId = $this->validateToken();
        
        $log = array(
            'user_id' => $userId,
            'action' => $action,
            'data' => json_encode($data),
            'ip' => $_SERVER['REMOTE_ADDR'],
            'timestamp' => date('Y-m-d H:i:s')
        );
        
        $this->app->db->insert('audit_logs', $log);
        $this->app->ticketingApi->createAuditTicket($log);
    }

    private function sendNotification($userId, $message)
    {
        // SMS via external API
        $this->app->soapClient->call('SMSGateway.send', array(
            'user_id' => $userId,
            'message' => $message
        ));
        
        // Email
        $this->app->mailer->send($userId, 'Notification', $message);
        
        // Push notification
        $this->app->apiClient->post('NotificationAPI/push', array(
            'user_id' => $userId,
            'text' => $message
        ));
    }

    public function indexAction()
    {
        $this->checkPermission('escalation.view');
        
        $sql = "SELECT * FROM escalations ORDER BY created_at DESC LIMIT 100";
        $data = $this->app->db->fetchAll($sql);
        
        $this->app->ticketingApi->log('escalation.view');
        $this->logAction('escalation.view', array('count' => count($data)));
        
        echo json_encode($this->formatResponse($data));
    }

}
