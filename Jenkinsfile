pipeline{
    agent any

    options{
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
    }
    stages{
        stage('checkout'){
            steps{
                echo 'Checking out code...'
                echo 'Checking out code...'
                git branch: 'master',
                    credentialsId: 'github-token',
                    url: 'https://github.com/gshankar333/vulnmart.git'
            }
        }
        stage('SAST Scan'){
            steps{
                echo 'Running SAST Scan...'
                sh '''
                    docker run -rm -v "$WORKSPACE":/src -w /src semgrep/semgrep:latest semgrep scan --config p/default 
                    --sarif --output semgrep-results.sarif --error
                '''
            }
        }
    }
}