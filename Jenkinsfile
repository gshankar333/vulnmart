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
                    semgrep scan --config p/default --sarif --output semgrep-results.sarif --error
                '''
            }
            post{
                always{
                    echo 'publishing SAST scan results...',
                    archiveArtifacts artifacts: 'semgrep-results.sarif', allowEmptyArchive: true    
                }
            }
        }
    }
}