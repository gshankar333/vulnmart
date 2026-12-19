pipeline{
    agent any

    stages{
        stage('checkout'){
            steps{
                echo 'Checking out code...'
                git branch: 'master',
                    credentialsId: 'github-token',
                    url: 'https://github.com/gshankar333/vulnmart.git'
            }
        }
    }
}