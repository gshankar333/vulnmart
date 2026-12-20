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
    }
}